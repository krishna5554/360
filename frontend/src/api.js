const TOKEN_KEY = "p360.token";

export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const setToken = (t) =>
  t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY);

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

function messageFrom(body, status) {
  const d = body && body.detail;
  if (typeof d === "string") return d;
  if (Array.isArray(d))
    return d.map((e) => `${(e.loc || []).slice(-1)[0]}: ${e.msg}`).join("; ");
  return `Request failed (${status})`;
}

export async function api(path, { method = "GET", body, form } = {}) {
  const headers = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const res = await fetch(path, {
    method,
    headers,
    body: form ?? (body !== undefined ? JSON.stringify(body) : undefined),
  });
  const data = await res.json().catch(() => null);
  if (res.status === 401 && token) {
    setToken(null);
    window.dispatchEvent(new Event("p360:signed-out"));
  }
  if (!res.ok) throw new ApiError(messageFrom(data, res.status), res.status);
  if (method !== "GET") window.dispatchEvent(new Event("p360:refresh-badges"));
  return data;
}

export function upload(path, file) {
  const form = new FormData();
  form.append("file", file);
  return api(path, { method: "POST", form });
}

export const fmt = {
  money: (v, cur = "£") =>
    v == null ? "—" : `${cur}${Math.round(v).toLocaleString("en-GB")}`,
  num: (v, dp = 0) =>
    v == null
      ? "—"
      : Number(v).toLocaleString("en-GB", {
          minimumFractionDigits: dp,
          maximumFractionDigits: dp,
        }),
  days: (v) =>
    v == null
      ? "—"
      : Number(v).toLocaleString("en-GB", { maximumFractionDigits: 2 }),
  date: (s) =>
    s
      ? new Date(s).toLocaleDateString("en-GB", {
          day: "2-digit",
          month: "short",
          year: "numeric",
        })
      : "—",
  dateTime: (s) =>
    s
      ? new Date(s).toLocaleString("en-GB", {
          dateStyle: "short",
          timeStyle: "medium",
        })
      : "—",
  month: (m) => {
    if (!m) return "";
    const [y, mo] = m.split("-");
    return new Date(+y, +mo - 1, 1).toLocaleDateString("en-GB", {
      month: "short",
      year: "2-digit",
    });
  },
  monthLong: (m) => {
    const [y, mo] = m.split("-");
    return new Date(+y, +mo - 1, 1).toLocaleDateString("en-GB", {
      month: "long",
      year: "numeric",
    });
  },
};
