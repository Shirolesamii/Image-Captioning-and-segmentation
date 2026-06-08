const USERS_KEY = "visionWorkspaceUsers";
const SESSION_KEY = "visionWorkspaceSession";

function getUsers() {
  return JSON.parse(localStorage.getItem(USERS_KEY) || "[]");
}

function saveUsers(users) {
  localStorage.setItem(USERS_KEY, JSON.stringify(users));
}

function normalizeEmail(email) {
  return email.trim().toLowerCase();
}

function findUserByEmail(email) {
  const normalizedEmail = normalizeEmail(email);
  return getUsers().find((user) => user.email === normalizedEmail);
}

function createUser(fullName, email, password) {
  const normalizedEmail = normalizeEmail(email);

  if (findUserByEmail(normalizedEmail)) {
    return { ok: false, message: "An account already exists with this email address." };
  }

  const users = getUsers();
  users.push({
    fullName: fullName.trim(),
    email: normalizedEmail,
    password,
    createdAt: new Date().toISOString(),
  });
  saveUsers(users);

  return { ok: true };
}

function loginUser(email, password) {
  const user = findUserByEmail(email);

  if (!user || user.password !== password) {
    return { ok: false, message: "Invalid email or password. Please create an account first." };
  }

  localStorage.setItem(
    SESSION_KEY,
    JSON.stringify({
      email: user.email,
      fullName: user.fullName,
      loginAt: new Date().toISOString(),
    })
  );

  return { ok: true };
}

function resetUserPassword(email, password) {
  const normalizedEmail = normalizeEmail(email);
  const users = getUsers();
  const userIndex = users.findIndex((user) => user.email === normalizedEmail);

  if (userIndex === -1) {
    return { ok: false, message: "No account found with this email address." };
  }

  users[userIndex].password = password;
  saveUsers(users);

  return { ok: true };
}

function getCurrentSession() {
  return JSON.parse(localStorage.getItem(SESSION_KEY) || "null");
}

function logoutUser() {
  localStorage.removeItem(SESSION_KEY);
}
