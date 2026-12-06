import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { after, before, beforeEach, test } from 'node:test';
import {
  assertFails,
  assertSucceeds,
  initializeTestEnvironment
} from '@firebase/rules-unit-testing';
import {
  addDoc,
  collection,
  deleteDoc,
  doc,
  getDoc,
  getDocs,
  query,
  serverTimestamp,
  setDoc,
  updateDoc,
  where
} from 'firebase/firestore';

const projectId = 'demo-medoc-firestore-rules';
const profiles = [
  ['patient-1', 'patient', 'verified'],
  ['patient-2', 'patient', 'verified'],
  ['patient-pending', 'patient', 'pending'],
  ['doctor-1', 'doctor', 'verified'],
  ['doctor-2', 'doctor', 'verified'],
  ['doctor-pending', 'doctor', 'pending']
];

let testEnv;

const chatData = (patientId, doctorId, participants = [patientId, doctorId]) => ({
  participants,
  patientId,
  doctorId,
  patientName: patientId,
  doctorName: doctorId,
  lastMessage: '',
  lastUpdated: serverTimestamp()
});

const messageData = (senderId, receiverId, text = 'Test message', attachment = null) => ({
  senderId,
  receiverId,
  senderName: senderId,
  text,
  attachment,
  timestamp: serverTimestamp()
});

const seedChat = async (patientId = 'patient-1', doctorId = 'doctor-1') => {
  await testEnv.withSecurityRulesDisabled(async (context) => {
    await setDoc(
      doc(context.firestore(), 'chats', `${patientId}_${doctorId}`),
      chatData(patientId, doctorId)
    );
    await setDoc(
      doc(context.firestore(), 'chats', `${patientId}_${doctorId}`, 'messages', 'existing'),
      messageData(patientId, doctorId, 'Existing conversation')
    );
  });
  return `${patientId}_${doctorId}`;
};

before(async () => {
  testEnv = await initializeTestEnvironment({
    projectId,
    firestore: {
      rules: readFileSync(resolve('firestore.rules'), 'utf8')
    }
  });
});

after(async () => {
  await testEnv.cleanup();
});

beforeEach(async () => {
  await testEnv.clearFirestore();
  await testEnv.withSecurityRulesDisabled(async (context) => {
    await Promise.all(profiles.map(([uid, role, verificationStatus]) =>
      setDoc(doc(context.firestore(), 'users', uid), {
        uid,
        role,
        verificationStatus
      })
    ));
  });
});

test('a verified patient can contact any verified doctor and the doctor can reply', async () => {
  const patientDb = testEnv.authenticatedContext('patient-1').firestore();
  const doctorDb = testEnv.authenticatedContext('doctor-2').firestore();
  const chatId = 'patient-1_doctor-2';

  await assertSucceeds(setDoc(
    doc(patientDb, 'chats', chatId),
    chatData('patient-1', 'doctor-2')
  ));
  await assertSucceeds(updateDoc(doc(patientDb, 'chats', chatId), {
    lastMessage: 'Test message'
  }));
  await assertSucceeds(addDoc(
    collection(patientDb, 'chats', chatId, 'messages'),
    messageData('patient-1', 'doctor-2')
  ));
  await assertSucceeds(getDoc(doc(doctorDb, 'chats', chatId)));
  await assertSucceeds(addDoc(
    collection(doctorDb, 'chats', chatId, 'messages'),
    messageData('doctor-2', 'patient-1', 'Doctor reply')
  ));

  const patientMessages = await assertSucceeds(
    getDocs(collection(patientDb, 'chats', chatId, 'messages'))
  );
  assert.equal(patientMessages.size, 2);
});

test('a verified doctor can initiate a conversation and exchange attachments', async () => {
  const doctorDb = testEnv.authenticatedContext('doctor-1').firestore();
  const patientDb = testEnv.authenticatedContext('patient-2').firestore();
  const chatId = 'patient-2_doctor-1';
  const attachment = {
    type: 'file',
    title: 'Prescription.pdf',
    size: '340 Ko',
    icon: 'fa-file-prescription'
  };

  await assertSucceeds(setDoc(
    doc(doctorDb, 'chats', chatId),
    chatData('patient-2', 'doctor-1')
  ));
  const messageRef = await assertSucceeds(addDoc(
    collection(doctorDb, 'chats', chatId, 'messages'),
    messageData('doctor-1', 'patient-2', 'Prescription sent', attachment)
  ));
  const message = await assertSucceeds(getDoc(doc(patientDb, messageRef.path)));

  assert.deepEqual(message.data().attachment, attachment);
  await assertSucceeds(deleteDoc(doc(patientDb, messageRef.path)));
});

test('verified participants can query only conversations assigned to their UID', async () => {
  const patientDb = testEnv.authenticatedContext('patient-1').firestore();
  const doctorDb = testEnv.authenticatedContext('doctor-1').firestore();
  const outsiderDb = testEnv.authenticatedContext('patient-2').firestore();
  await seedChat();

  const patientChats = await assertSucceeds(getDocs(query(
    collection(patientDb, 'chats'),
    where('patientId', '==', 'patient-1')
  )));
  assert.equal(patientChats.size, 1);

  const doctorChats = await assertSucceeds(getDocs(query(
    collection(doctorDb, 'chats'),
    where('doctorId', '==', 'doctor-1')
  )));
  assert.equal(doctorChats.size, 1);
  await assertFails(getDocs(collection(outsiderDb, 'chats')));
});

test('nonparticipants cannot read, write, update, or delete another conversation', async () => {
  const outsiderDb = testEnv.authenticatedContext('patient-2').firestore();
  const chatId = await seedChat();
  const chatRef = doc(outsiderDb, 'chats', chatId);
  const messageRef = doc(outsiderDb, 'chats', chatId, 'messages', 'existing');

  await assertFails(getDoc(chatRef));
  await assertFails(getDocs(collection(outsiderDb, 'chats', chatId, 'messages')));
  await assertFails(addDoc(
    collection(outsiderDb, 'chats', chatId, 'messages'),
    messageData('patient-2', 'doctor-1')
  ));
  await assertFails(updateDoc(chatRef, {
    participants: ['patient-1', 'doctor-1', 'patient-2']
  }));
  await assertFails(deleteDoc(messageRef));
  await assertFails(deleteDoc(chatRef));
});

test('unverified patients and doctors cannot create or access conversations', async () => {
  const pendingPatientDb = testEnv.authenticatedContext('patient-pending').firestore();
  const pendingDoctorDb = testEnv.authenticatedContext('doctor-pending').firestore();
  const verifiedPatientDb = testEnv.authenticatedContext('patient-1').firestore();
  const chatId = await seedChat();

  await assertFails(setDoc(
    doc(pendingPatientDb, 'chats', 'patient-pending_doctor-1'),
    chatData('patient-pending', 'doctor-1')
  ));
  await assertFails(setDoc(
    doc(verifiedPatientDb, 'chats', 'patient-1_doctor-pending'),
    chatData('patient-1', 'doctor-pending')
  ));
  await assertFails(getDoc(doc(pendingDoctorDb, 'chats', chatId)));
});

test('participants cannot impersonate another sender or change the conversation pair', async () => {
  const patientDb = testEnv.authenticatedContext('patient-1').firestore();
  const chatId = await seedChat();
  const chatRef = doc(patientDb, 'chats', chatId);

  await assertFails(addDoc(
    collection(patientDb, 'chats', chatId, 'messages'),
    messageData('patient-2', 'doctor-1')
  ));
  await assertFails(addDoc(
    collection(patientDb, 'chats', chatId, 'messages'),
    messageData('patient-1', 'doctor-2')
  ));
  await assertFails(updateDoc(chatRef, {
    participants: ['patient-1', 'doctor-2'],
    doctorId: 'doctor-2'
  }));
});

test('only the author can edit message text or attachments, while the recipient can mark it read', async () => {
  const patientDb = testEnv.authenticatedContext('patient-1').firestore();
  const doctorDb = testEnv.authenticatedContext('doctor-1').firestore();
  const chatId = await seedChat();
  const messageRef = doc(patientDb, 'chats', chatId, 'messages', 'existing');
  const attachment = {
    type: 'file',
    title: 'Updated.pdf',
    size: '340 Ko',
    icon: 'fa-file-prescription'
  };

  await assertFails(updateDoc(doc(doctorDb, messageRef.path), {
    text: 'Changed by recipient'
  }));
  await assertFails(updateDoc(doc(doctorDb, messageRef.path), {
    attachment
  }));
  await assertSucceeds(updateDoc(messageRef, {
    text: 'Edited by author'
  }));
  await assertSucceeds(updateDoc(messageRef, {
    attachment
  }));
  await assertSucceeds(updateDoc(doc(doctorDb, messageRef.path), {
    isRead: true
  }));
  await assertSucceeds(updateDoc(doc(doctorDb, messageRef.path), {
    readAt: serverTimestamp()
  }));
  await assertSucceeds(updateDoc(doc(doctorDb, messageRef.path), {
    isRead: true,
    readAt: serverTimestamp()
  }));
  await assertFails(updateDoc(doc(doctorDb, messageRef.path), {
    isRead: false
  }));
  await assertFails(updateDoc(doc(doctorDb, messageRef.path), {
    readAt: new Date(0)
  }));
  await assertFails(updateDoc(messageRef, {
    isRead: true,
    readAt: serverTimestamp()
  }));
  await assertFails(updateDoc(doc(doctorDb, messageRef.path), {
    senderId: 'doctor-1'
  }));
});

test('conversation creation requires exactly one verified patient and one verified doctor', async () => {
  const patientDb = testEnv.authenticatedContext('patient-1').firestore();

  await assertFails(setDoc(
    doc(patientDb, 'chats', 'two-patients'),
    chatData('patient-1', 'patient-2')
  ));
  await assertFails(setDoc(
    doc(patientDb, 'chats', 'extra-participant'),
    chatData('patient-1', 'doctor-1', ['patient-1', 'doctor-1', 'patient-2'])
  ));
  await assertFails(setDoc(
    doc(patientDb, 'chats', 'mismatched-participants'),
    chatData('patient-1', 'doctor-1', ['patient-1', 'doctor-2'])
  ));
});

test('an admin claim alone does not grant access to participant conversations', async () => {
  const adminDb = testEnv.authenticatedContext('admin-user', { admin: true }).firestore();
  const chatId = await seedChat();

  await assertFails(getDoc(doc(adminDb, 'chats', chatId)));
});
