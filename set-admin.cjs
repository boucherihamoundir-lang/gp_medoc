const { initializeApp, cert } = require("firebase-admin/app");
const { getAuth } = require("firebase-admin/auth");

const serviceAccount = require("./serviceAccountKey.json");

async function main() {
  const uid = process.argv[2];

  if (!uid) {
    throw new Error("Please provide the Firebase user UID.");
  }

  if (serviceAccount.project_id !== "drzone-ad80f") {
    throw new Error("Wrong Firebase project.");
  }

  const app = initializeApp({
    credential: cert(serviceAccount)
  });

  const auth = getAuth(app);
  const user = await auth.getUser(uid);

  await auth.setCustomUserClaims(uid, {
    ...(user.customClaims || {}),
    admin: true
  });

  console.log("Admin permission granted successfully!");
  console.log("Account:", user.email);
}

main().catch(error => {
  console.error("Error:", error.message);
  process.exitCode = 1;
});