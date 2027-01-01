let mode = "off";
let supabase = null;
let resetToken = "";
const KEY = "briefready-local-user";
const RETURN = "briefready-google";

const read = () => { try { return JSON.parse(localStorage.getItem(KEY)); } catch { return null; } };
const write = (user) => { try { user ? localStorage.setItem(KEY, JSON.stringify(user)) : localStorage.removeItem(KEY); } catch { } };
const flag = (on) => { try { const was = sessionStorage.getItem(RETURN); on ? sessionStorage.setItem(RETURN, "1") : sessionStorage.removeItem(RETURN); return !!was; } catch { return false; } };
const toUser = (session) => {
  if (!session) return null;
  const { user_metadata: about = {}, email = "" } = session.user;
  return {
    name: about.name || about.full_name || "Account",
    photo: about.avatar_url || about.picture || "",
    how: email.endsWith(".invalid") ? "Username account" : email,
  };
};

const PROBLEMS = {
  user_already_exists: "This email already has an account. Sign in, or reset your password.",
  email_exists: "This email already has an account. Sign in, or reset your password.",
  username_taken: "This username is taken. Please try another one.",
  invalid_credentials: "The username, email or password is wrong.",
  unexpected_failure: "This username may already be taken. Please try another one.",
  weak_password: "Please choose a longer or less common password.",
  signup_disabled: "New accounts are turned off on this server.",
  email_provider_disabled: "Email accounts are turned off on this server.",
  over_request_rate_limit: "Too many tries. Please wait a few minutes.",
  over_email_send_rate_limit: "Too many emails were sent just now. Please try again in an hour.",
  email_address_not_authorized: "This server cannot send email to this address yet.",
  email_address_invalid: "Please check the email address.",
  validation_failed: "Please check the email address.",
  email_not_confirmed: "Please open the link we sent to your email first.",
  same_password: "Please choose a password you have not used here before.",
  otp_expired: "This reset link is old or was already used. Please ask for a new one.",
};

const fail = (error, text) => { if (error) throw new Error(PROBLEMS[error.code] ?? text); };

export async function startAuth(config, onChange, onReset) {
  mode = config.accounts;
  if (mode === "local") { const saved = read(); onChange(saved && { how: "Account on this laptop", ...saved }); }
  if (mode !== "supabase") return { google: false };

  const params = new URLSearchParams(location.search);
  const problem = params.get("error") ? params.get("error_description") || "Google sign-in was cancelled." : "";
  if (params.get("type") === "recovery") resetToken = params.get("token_hash") ?? "";
  if (problem || resetToken) history.replaceState(null, "", location.pathname);

  const { createClient } = await import("@supabase/supabase-js");
  supabase = createClient(config.supabase_url, config.supabase_key, { auth: { flowType: "pkce" } });
  supabase.auth.onAuthStateChange((event, session) => { onChange(toUser(session)); if (event === "PASSWORD_RECOVERY") onReset(); });
  const { data } = await supabase.auth.getSession();
  onChange(toUser(data.session));
  if (resetToken) onReset();
  const settings = await fetch(`${config.supabase_url}/auth/v1/settings`, { headers: { apikey: config.supabase_key } }).then((r) => r.json()).catch(() => null);
  const returned = flag(false);
  return { google: !!settings?.external?.google, returned: returned && !!data.session, problem: returned && !data.session && !problem ? "Google sign-in did not finish. Please try again." : problem };
}

export async function getToken() {
  if (mode === "local") return read()?.token;
  if (!supabase) return null;
  return (await supabase.auth.getSession()).data.session?.access_token;
}

export async function signInWithGoogle() {
  flag(true);
  const { error } = await supabase.auth.signInWithOAuth({ provider: "google", options: { redirectTo: `${location.origin}/`, queryParams: { prompt: "select_account" } } });
  if (error) { flag(false); throw new Error("Google sign-in could not start. Please try again."); }
}

export async function signInWithPassword({ create, username, email, password }) {
  if (mode === "local") {
    const reply = await fetch("/api/local-account", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ create, username, email, password }) });
    const data = await reply.json().catch(() => null);
    if (!reply.ok) throw new Error(typeof data?.detail === "string" ? data.detail : "Please check the username and password.");
    const user = { ...data, how: "Account on this laptop" };
    write(user);
    return user;
  }
  const name = username.trim();
  const broken = "Sign-in did not work. Please try again.";
  if (create) {
    const free = await supabase.rpc("username_free", { p_username: name });
    fail(free.error, broken);
    if (!free.data) throw new Error(PROBLEMS.username_taken);
  } else if (name.includes("@")) {
    email = name.toLowerCase();
  } else {
    const found = await supabase.rpc("sign_in_email", { p_username: name, p_password: password });
    fail(found.error, broken);
    if (found.data?.wait) throw new Error("Too many wrong tries. Wait 15 minutes, or sign in with your email.");
    if (!found.data?.email) throw new Error(PROBLEMS.invalid_credentials);
    email = found.data.email;
  }
  const { data, error } = create
    ? await supabase.auth.signUp({ email: email.trim().toLowerCase(), password, options: { data: { name, username: name.toLowerCase() }, emailRedirectTo: `${location.origin}/` } })
    : await supabase.auth.signInWithPassword({ email, password });
  fail(error, broken);
  if (!data.session) throw new Error(PROBLEMS.email_not_confirmed);
  return toUser(data.session);
}

export async function sendReset(email) {
  const { error } = await supabase.auth.resetPasswordForEmail(email.trim(), { redirectTo: `${location.origin}/` });
  fail(error, "The email could not be sent. Please try again later.");
}

export async function setNewPassword(password) {
  if (resetToken) {
    const { error } = await supabase.auth.verifyOtp({ token_hash: resetToken, type: "recovery" });
    fail(error, PROBLEMS.otp_expired);
    resetToken = "";
  }
  const { data, error } = await supabase.auth.updateUser({ password });
  fail(error, "The password could not be changed. Please ask for a new link.");
  return toUser({ user: data.user });
}

export async function signOut() {
  write(null);
  if (supabase) await supabase.auth.signOut({ scope: "local" });
}
