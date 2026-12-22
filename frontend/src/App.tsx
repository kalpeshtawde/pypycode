import { Routes, Route } from "react-router-dom";
import Layout from "./components/Layout";
import HomePage from "./pages/HomePage";
import ProblemsPage from "./pages/ProblemsPage";
import ProblemPage from "./pages/ProblemPage";
import LeaderboardPage from "./pages/LeaderboardPage";
import AuthPage from "./pages/AuthPage";
import ContactPage from "./pages/ContactPage";
import TermsPage from "./pages/TermsPage";
import PrivacyPage from "./pages/PrivacyPage";
import AboutPage from "./pages/AboutPage";
import ProfilePage from "./pages/ProfilePage";
import ProblemIngestPage from "./pages/ProblemIngestPage";
import PricingPage from "./pages/PricingPage";
import NotFoundPage from "./pages/NotFoundPage";
import AdminUsersPage from "./pages/AdminUsersPage";
import RequireAdmin from "./components/RequireAdmin";
import AlgorithmsPage from "./pages/AlgorithmsPage";
import AlgorithmDetailPage from "./pages/AlgorithmDetailPage";
import SystemDesignPage from "./pages/SystemDesignPage";
import SystemDesignDetailPage from "./pages/SystemDesignDetailPage";
import CollectionsPage from "./pages/CollectionsPage";
import CollectionDetailPage from "./pages/CollectionDetailPage";

export default function App() {
  return (
    <>
      <div className="noise-overlay" />
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<HomePage />} />
          <Route path="problems" element={<ProblemsPage />} />
          <Route path="problems/:slug" element={<ProblemPage />} />
          <Route path="algorithms" element={<AlgorithmsPage />} />
          <Route path="algorithms/:slug" element={<AlgorithmDetailPage />} />
          <Route path="system-design" element={<SystemDesignPage />} />
          <Route path="system-design/:slug" element={<SystemDesignDetailPage />} />
          <Route path="playground/:slug" element={<ProblemPage practice />} />
          <Route path="collections" element={<CollectionsPage />} />
          <Route path="collections/:tag" element={<CollectionDetailPage />} />
          <Route path="leaderboard" element={<LeaderboardPage />} />
          <Route path="auth" element={<AuthPage />} />
          <Route path="profile" element={<ProfilePage />} />
          <Route path="pricing" element={<PricingPage />} />
          <Route path="contact" element={<ContactPage />} />
          <Route path="problem-ingest" element={<ProblemIngestPage />} />
          <Route path="terms" element={<TermsPage />} />
          <Route path="privacy" element={<PrivacyPage />} />
          <Route path="about" element={<AboutPage />} />
          <Route
            path="manage/users"
            element={
              <RequireAdmin>
                <AdminUsersPage />
              </RequireAdmin>
            }
          />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </>
  );
}
