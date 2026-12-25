export interface TestCase {
  serialNumber: number;
  function: string;
  input: string;
  expectedOutput: string;
}

export interface Problem {
  id: string;
  slug: string;
  title: string;
  difficulty: "easy" | "medium" | "hard";
  description: string;
  illustration?: string | null;
  illustrationFormat?: "html" | "mermaid";
  illustrationSource?: string | null;
  starterCode: string;
  examples: { input: string; output: string; explanation?: string }[];
  testCases?: TestCase[];
  tags: string[];
  createdAt: string;
}

export interface Submission {
  id: number;
  status: "pending" | "running" | "accepted" | "wrong_answer" | "time_limit" | "runtime_error";
  passedTests: number;
  totalTests: number;
  runtimeMs: number | null;
  memoryKb: number | null;
  errorOutput: string | null;
  createdAt: string;
}

export interface LeaderboardEntry {
  rank: number;
  username: string;
  solved: number;
}

export interface User {
  id: string;
  username: string;
  email: string;
  firstName?: string | null;
  lastName?: string | null;
  screenName?: string | null;
  isAdmin?: boolean;
}

export interface ProfileStats {
  totalSubmissions: number;
  acceptedSubmissions: number;
  solvedProblems: number;
  acceptanceRate: number;
}

export interface ProfileActivity {
  submissionId: string;
  problemId: string;
  problemSlug: string;
  problemTitle: string;
  status: string;
  passedTests: number | null;
  totalTests: number | null;
  runtimeMs: number | null;
  memoryKb: number | null;
  createdAt: string;
}

export interface UserProfile {
  id: string;
  username: string;
  email: string;
  firstName: string | null;
  lastName: string | null;
  screenName: string | null;
  isAdmin: boolean;
  createdAt: string | null;
  stats: ProfileStats;
  activity: ProfileActivity[];
}

export interface FeatureFlag {
  id: string;
  name: string;
  enabled: boolean;
  createdAt: string | null;
  updatedAt: string | null;
}

export interface BillingTrialStatus {
  isActive: boolean;
  used: boolean;
  daysRemaining: number;
  startedAt: string | null;
  endsAt: string | null;
}

export interface BillingSubscriptionSnapshot {
  id: string;
  status: string;
  stripeProductId: string;
  stripePriceId?: string | null;
  stripeCustomerId?: string | null;
  stripeSubscriptionId?: string | null;
  amountCents: number;
  currency: string;
  interval: string;
  currentPeriodStart?: string | null;
  currentPeriodEnd?: string | null;
  cancelAtPeriodEnd: boolean;
  canceledAt?: string | null;
  createdAt?: string | null;
  updatedAt?: string | null;
}

export interface BillingAccessStatus {
  accessStatus: "none" | "trialing" | "trial_expired" | "subscribed";
  subscriptionStatus: string;
  trial: BillingTrialStatus;
  subscription: BillingSubscriptionSnapshot | null;
}

export interface Project {
  id: string;
  name: string;
  isDefault: boolean;
  createdAt: string | null;
  // AI-authored metadata (null for hand-created projects).
  goal?: string | null;
  strategy?: string | null;
  level?: string | null;
  explanation?: string | null;
  aiMetadata?: Record<string, unknown> | null;
}

export interface AdminUser {
  id: string;
  username: string;
  email: string;
  screenName?: string | null;
  firstName?: string | null;
  lastName?: string | null;
  isAdmin: boolean;
  provider: "google" | "password";
  createdAt: string | null;
  submissions: number;
  solved: number;
  lastActivityAt: string | null;
  accessStatus: BillingAccessStatus["accessStatus"];
  subscriptionStatus: string;
  trial: BillingTrialStatus;
  subscription: BillingSubscriptionSnapshot | null;
}

export interface AdminUsersSummary {
  totalUsers: number;
  newThisWeek: number;
  activeTrials: number;
  activeSubscriptions: number;
}

export interface AdminUsersResponse {
  users: AdminUser[];
  pagination: {
    page: number;
    perPage: number;
    total: number;
    totalPages: number;
  };
  summary: AdminUsersSummary;
}

export interface AlgorithmComplexity {
  label: string;
  value: string;
  tone: "good" | "mid" | "bad" | null;
  note: string | null;
}

export interface AlgorithmSummary {
  id: string;
  slug: string;
  name: string;
  tagline: string;
  categorySlug: string;
  categoryTitle: string;
  complexities: AlgorithmComplexity[];
}

export interface AlgorithmStep {
  position: number;
  title: string;
  detail: string;
}

export interface AlgorithmDiagram {
  position: number;
  title: string;
  caption: string | null;
  html: string;
}

export interface AlgorithmAttribute {
  label: string;
  value: string;
}

export interface AlgorithmDetail extends AlgorithmSummary {
  definition: string;
  pythonExample: string;
  notes: string | null;
  videoUrl: string | null;
  videoTitle: string | null;
  whenToUse: string[];
  whenNotToUse: string[];
  interviewNote: string | null;
  steps: AlgorithmStep[];
  diagrams: AlgorithmDiagram[];
  attributes: AlgorithmAttribute[];
}

export interface AlgorithmCategory {
  slug: string;
  title: string;
  description: string | null;
  count: number;
}

export interface SystemDesignAttribute {
  label: string;
  value: string;
}

export interface SystemDesignSummary {
  id: string;
  slug: string;
  name: string;
  tagline: string;
  summary: string;
  categorySlug: string;
  categoryTitle: string;
  attributes: SystemDesignAttribute[];
}

export interface SystemDesignSection {
  position: number;
  title: string;
  body: string;
  variant: "default" | "callout";
}

export interface SystemDesignDiagram {
  position: number;
  title: string;
  caption: string | null;
  html: string;
  format: "html" | "mermaid";
  source: string | null;
}

export interface SystemDesignDetail extends SystemDesignSummary {
  videoUrl: string | null;
  videoTitle: string | null;
  sections: SystemDesignSection[];
  diagrams: SystemDesignDiagram[];
}

export interface SystemDesignCategory {
  slug: string;
  title: string;
  description: string | null;
  count: number;
}
