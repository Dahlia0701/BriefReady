import { getToken } from "./auth.js";

export async function api(path, { method = "GET", json, form } = {}) {
  const headers = {};
  const token = await getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (json !== undefined) headers["Content-Type"] = "application/json";
  let reply;
  try {
    reply = await fetch(`/api${path}`, { method, headers, body: form ?? (json !== undefined ? JSON.stringify(json) : undefined) });
  } catch {
    throw new Error("We could not reach the server. Check your internet and try again.");
  }
  const data = await reply.json().catch(() => null);
  if (!reply.ok) {
    const error = new Error(typeof data?.detail === "string" ? data.detail : "Something went wrong. Please check the text and try again.");
    error.status = reply.status;
    throw error;
  }
  return data;
}
