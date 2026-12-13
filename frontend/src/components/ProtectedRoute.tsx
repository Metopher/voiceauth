import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { Navigate } from "react-router-dom";
import { getMe } from "../services/api";
import type { User } from "../services/api";

// Checks the session once and hands the signed-in user to the page.
type Props = { children: (user: User) => ReactNode };

export default function ProtectedRoute({ children }: Props) {
  const [token] = useState(() => sessionStorage.getItem("session_token"));
  const [state, setState] = useState<"loading" | "denied" | User>(token ? "loading" : "denied");

  useEffect(() => {
    if (!token) return;
    getMe(token)
      .then(setState)
      .catch(() => {
        // token is invalid or expired: clear it and send them to sign in
        sessionStorage.removeItem("session_token");
        setState("denied");
      });
  }, [token]);

  if (state === "loading") return <p className="center-note">Checking your session…</p>;
  if (state === "denied") return <Navigate to="/signin" replace />;
  return <>{children(state)}</>;
}
