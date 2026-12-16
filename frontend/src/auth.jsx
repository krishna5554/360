import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";
import { api, getToken, setToken } from "./api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (!getToken()) return setReady(true);
    api("/api/auth/me")
      .then(setUser)
      .catch(() => setToken(null))
      .finally(() => setReady(true));
  }, []);

  useEffect(() => {
    const out = () => setUser(null);
    window.addEventListener("p360:signed-out", out);
    return () => window.removeEventListener("p360:signed-out", out);
  }, []);

  const login = useCallback(async (email, password) => {
    const res = await api("/api/auth/login", {
      method: "POST",
      body: { email, password },
    });
    setToken(res.token);
    setUser(res.user);
    return res.user;
  }, []);

  const logout = useCallback(() => {
    setToken(null);
    setUser(null);
  }, []);

  return (
    <AuthContext.Provider value={{ user, ready, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);

/** What each role may do in the UI. The API enforces the same rules. */
const RULES = {
  manageUsers: ["admin"],
  editRates: ["admin", "finance"],
  editFx: ["admin", "finance"],
  editEmployees: ["admin", "pmo"],
  editClientNames: ["admin", "pmo"],
  uploadTimesheets: ["admin", "pmo"],
  editJobCodes: ["admin", "pmo"],
  editLeave: ["admin", "pmo"],
  buildRecon: ["admin", "pmo"],
  signOff: ["admin", "pmo"],
  seeDelivery: ["admin", "pmo", "finance", "management"],
  seeFinancials: ["admin", "pmo", "finance", "management"],
  seeAudit: ["admin", "finance", "management"],
  seeEmployees: ["admin", "pmo", "finance", "management"],
};

export const can = (user, action) =>
  !!user && (RULES[action] || []).includes(user.role);
