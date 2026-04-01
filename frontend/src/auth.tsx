import { createContext, useContext, useEffect, useMemo, useState } from "react";
import {
  COOKIE_SESSION_TOKEN,
  login as apiLogin,
  logout as apiLogout,
  me as apiMe,
  refresh as apiRefresh
} from "./api";
import type { User } from "./types";

interface AuthContextValue {
  user: User | null;
  token: string | null;
  ready: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    apiMe()
      .then((userData) => {
        setToken(COOKIE_SESSION_TOKEN);
        setUser(userData);
        setReady(true);
      })
      .catch(() => {
        apiRefresh()
          .then(async () => {
            setToken(COOKIE_SESSION_TOKEN);
            const userData = await apiMe();
            setUser(userData);
          })
          .catch(() => {
            setToken(null);
            setUser(null);
          })
          .finally(() => setReady(true));
      });
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      token,
      ready,
      login: async (username: string, password: string) => {
        await apiLogin(username, password);
        const userData = await apiMe();
        setToken(COOKIE_SESSION_TOKEN);
        setUser(userData);
      },
      logout: () => {
        apiLogout().catch(() => {});
        setToken(null);
        setUser(null);
      }
    }),
    [token, user, ready]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
