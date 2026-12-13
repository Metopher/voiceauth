import { useNavigate } from "react-router-dom";
import AuthLayout from "../components/AuthLayout";
import type { User } from "../services/api";

export default function Success({ user }: { user: User }) {
  const navigate = useNavigate();

  const handleSignOut = () => {
    sessionStorage.removeItem("session_token");
    navigate("/signin");
  };

  return (
    <AuthLayout
      title="You're in."
      note="Replace this page with your own app. The session token proves both checks passed."
      steps={[
        { label: "Password", state: "done" },
        { label: "Voice check", state: "done" },
      ]}
    >
      <span className="badge">● Both checks passed</span>
      <h1>Signed in as {user.username}</h1>

      <dl className="details">
        <div><dt>Username</dt><dd>{user.username}</dd></div>
        <div><dt>Email</dt><dd>{user.email}</dd></div>
        <div><dt>User ID</dt><dd>{user.id}</dd></div>
        <div><dt>Verified by</dt><dd>Password and voice</dd></div>
      </dl>

      <button className="btn btn-ghost" onClick={handleSignOut}>Sign out</button>
    </AuthLayout>
  );
}
