import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { FormEvent, ReactNode, useMemo, useState } from "react";
import { Link, NavLink, Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";

import { ApiError, UserRole } from "./api/client";
import { AuthProvider } from "./auth";
import { useAuth } from "./auth-context";
import { Dashboard } from "./dashboard/Dashboard";
import { EventAnalysis } from "./events/EventAnalysis";
import { DataExplorer } from "./explorer/DataExplorer";
import { Reports } from "./reports/Reports";

interface NavItem {
  label: string;
  href: string;
  roles: UserRole[];
}

const roleRank: Record<UserRole, number> = {
  viewer: 1,
  analyst: 2,
  administrator: 3,
};

const navItems: NavItem[] = [
  { label: "Dashboard", href: "/", roles: ["viewer", "analyst", "administrator"] },
  { label: "Explore Data", href: "/explore", roles: ["viewer", "analyst", "administrator"] },
  { label: "Event Analysis", href: "/events", roles: ["analyst", "administrator"] },
  { label: "Import Data", href: "/import", roles: ["analyst", "administrator"] },
  { label: "Reports", href: "/reports", roles: ["analyst", "administrator"] },
  { label: "Administration", href: "/administration", roles: ["administrator"] },
  { label: "Help", href: "/help", roles: ["viewer", "analyst", "administrator"] },
];

function hasRequiredRole(role: UserRole, allowedRoles: UserRole[]): boolean {
  return allowedRoles.some((allowedRole) => roleRank[role] >= roleRank[allowedRole]);
}

function PageShell({
  title,
  kicker,
  children,
}: {
  title: string;
  kicker: string;
  children: ReactNode;
}) {
  return (
    <section className="mx-auto flex w-full max-w-7xl flex-1 flex-col gap-6 px-4 py-6 sm:px-6 lg:px-8">
      <div>
        <p className="text-sm font-semibold uppercase text-teal-700">{kicker}</p>
        <h1 className="mt-2 text-3xl font-semibold text-slate-950">{title}</h1>
      </div>
      {children}
    </section>
  );
}

function SimplePage({ title, kicker, body }: { title: string; kicker: string; body: string }) {
  return (
    <PageShell title={title} kicker={kicker}>
      <div className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm">
        <p className="max-w-3xl text-slate-700">{body}</p>
      </div>
    </PageShell>
  );
}

function LoginPage() {
  const { isAuthenticated, login, sessionExpired } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fieldErrors, setFieldErrors] = useState<{ email?: string; password?: string }>({});
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const routeState = location.state as { expired?: boolean; from?: { pathname?: string } } | null;
  const from = routeState?.from?.pathname ?? "/";

  if (isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  function validateForm(): boolean {
    const errors: { email?: string; password?: string } = {};
    if (!email.trim()) {
      errors.email = "Enter your email address.";
    } else if (!/^\S+@\S+\.\S+$/.test(email)) {
      errors.email = "Enter a valid email address.";
    }
    if (!password) {
      errors.password = "Enter your password.";
    }
    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitError(null);
    if (!validateForm()) {
      return;
    }
    setIsSubmitting(true);
    try {
      await login(email, password);
      navigate(from, { replace: true });
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        setSubmitError("The email or password was not recognised.");
      } else {
        setSubmitError("Sign in is unavailable. Check the API service and try again.");
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-100 px-4 py-10">
      <section className="w-full max-w-md rounded-lg border border-slate-200 bg-white p-6 shadow-sm">
        <p className="text-sm font-semibold uppercase text-teal-700">Secure access</p>
        <h1 className="mt-2 text-3xl font-semibold text-slate-950">BD25 Crowd Insights</h1>
        <p className="mt-3 text-sm text-slate-600">
          Sign in to inspect, analyse and report on Bradford city-centre footfall data.
        </p>

        {sessionExpired || routeState?.expired ? (
          <div
            className="mt-5 rounded-lg border border-amber-300 bg-amber-50 p-3 text-sm text-amber-950"
            role="alert"
          >
            Your session has expired. Sign in again to continue.
          </div>
        ) : null}

        {submitError ? (
          <div
            className="mt-5 rounded-lg border border-red-300 bg-red-50 p-3 text-sm text-red-950"
            role="alert"
          >
            {submitError}
          </div>
        ) : null}

        <form className="mt-6 flex flex-col gap-4" noValidate onSubmit={handleSubmit}>
          <div>
            <label className="block text-sm font-medium text-slate-800" htmlFor="email">
              Email address
            </label>
            <input
              aria-describedby={fieldErrors.email ? "email-error" : undefined}
              aria-invalid={Boolean(fieldErrors.email)}
              autoComplete="email"
              className="mt-2 w-full rounded-md border border-slate-300 px-3 py-2 text-slate-950 outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700"
              id="email"
              name="email"
              onChange={(event) => setEmail(event.target.value)}
              type="email"
              value={email}
            />
            {fieldErrors.email ? (
              <p className="mt-2 text-sm text-red-700" id="email-error">
                {fieldErrors.email}
              </p>
            ) : null}
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-800" htmlFor="password">
              Password
            </label>
            <input
              aria-describedby={fieldErrors.password ? "password-error" : undefined}
              aria-invalid={Boolean(fieldErrors.password)}
              autoComplete="current-password"
              className="mt-2 w-full rounded-md border border-slate-300 px-3 py-2 text-slate-950 outline-none focus:border-teal-700 focus:ring-2 focus:ring-teal-700"
              id="password"
              name="password"
              onChange={(event) => setPassword(event.target.value)}
              type="password"
              value={password}
            />
            {fieldErrors.password ? (
              <p className="mt-2 text-sm text-red-700" id="password-error">
                {fieldErrors.password}
              </p>
            ) : null}
          </div>

          <button
            className="rounded-md bg-teal-700 px-4 py-2 font-semibold text-white outline-none hover:bg-teal-800 focus:ring-2 focus:ring-teal-700 focus:ring-offset-2 disabled:cursor-not-allowed disabled:bg-slate-500"
            disabled={isSubmitting}
            type="submit"
          >
            {isSubmitting ? "Signing in" : "Sign in"}
          </button>
        </form>
      </section>
    </main>
  );
}

function ProtectedRoute({
  allowedRoles,
  children,
}: {
  allowedRoles: UserRole[];
  children: ReactNode;
}) {
  const { isAuthenticated, isLoading, sessionExpired, user } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-slate-50">
        <p
          className="rounded-lg border border-slate-200 bg-white px-4 py-3 text-slate-700 shadow-sm"
          role="status"
        >
          Checking your session
        </p>
      </main>
    );
  }

  if (!isAuthenticated || user === null) {
    return <Navigate to="/login" replace state={{ from: location, expired: sessionExpired }} />;
  }

  if (!hasRequiredRole(user.role, allowedRoles)) {
    return (
      <AppLayout>
        <PageShell title="Access restricted" kicker="Permission required">
          <div
            className="rounded-lg border border-amber-300 bg-amber-50 p-5 text-amber-950"
            role="alert"
          >
            Your account does not have permission to open this area.
          </div>
        </PageShell>
      </AppLayout>
    );
  }

  return <AppLayout>{children}</AppLayout>;
}

function AppLayout({ children }: { children: ReactNode }) {
  const { logout, user } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const visibleNav = useMemo(
    () => navItems.filter((item) => user && hasRequiredRole(user.role, item.roles)),
    [user],
  );

  async function handleLogout() {
    await logout();
    navigate("/login", { replace: true });
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-950">
      <a
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-white focus:px-3 focus:py-2 focus:text-teal-800 focus:ring-2 focus:ring-teal-700"
        href="#main-content"
      >
        Skip to content
      </a>
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white">
        <div className="flex h-16 items-center justify-between px-4 sm:px-6 lg:px-8">
          <div>
            <Link
              className="text-lg font-semibold text-slate-950 focus:outline-none focus:ring-2 focus:ring-teal-700"
              to="/"
            >
              BD25 Crowd Insights
            </Link>
            <p className="hidden text-xs text-slate-600 sm:block">
              Enterprise Pro supplementary assessment
            </p>
          </div>
          <div className="hidden items-center gap-4 md:flex">
            <div className="text-right">
              <p className="text-sm font-semibold text-slate-900">{user?.display_name}</p>
              <p className="text-xs capitalize text-slate-600">{user?.role}</p>
            </div>
            <button
              className="rounded-md border border-slate-300 px-3 py-2 text-sm font-medium text-slate-800 outline-none hover:bg-slate-100 focus:ring-2 focus:ring-teal-700"
              onClick={handleLogout}
              type="button"
            >
              Logout
            </button>
          </div>
          <button
            aria-controls="mobile-navigation"
            aria-expanded={mobileOpen}
            className="rounded-md border border-slate-300 px-3 py-2 text-sm font-medium text-slate-800 outline-none hover:bg-slate-100 focus:ring-2 focus:ring-teal-700 md:hidden"
            onClick={() => setMobileOpen((isOpen) => !isOpen)}
            type="button"
          >
            Menu
          </button>
        </div>
        {mobileOpen ? (
          <div
            className="border-t border-slate-200 bg-white px-4 py-3 md:hidden"
            id="mobile-navigation"
          >
            <Navigation items={visibleNav} onNavigate={() => setMobileOpen(false)} />
            <div className="mt-4 flex items-center justify-between border-t border-slate-200 pt-4">
              <div>
                <p className="text-sm font-semibold text-slate-900">{user?.display_name}</p>
                <p className="text-xs capitalize text-slate-600">{user?.role}</p>
              </div>
              <button
                className="rounded-md border border-slate-300 px-3 py-2 text-sm font-medium text-slate-800 outline-none hover:bg-slate-100 focus:ring-2 focus:ring-teal-700"
                onClick={handleLogout}
                type="button"
              >
                Logout
              </button>
            </div>
          </div>
        ) : null}
      </header>
      <div className="flex">
        <aside className="hidden min-h-[calc(100vh-4rem)] w-64 shrink-0 border-r border-slate-200 bg-white px-4 py-6 md:block">
          <Navigation items={visibleNav} />
        </aside>
        <main className="min-w-0 flex-1" id="main-content">
          {children}
        </main>
      </div>
    </div>
  );
}

function Navigation({ items, onNavigate }: { items: NavItem[]; onNavigate?: () => void }) {
  return (
    <nav aria-label="Primary">
      <ul className="flex flex-col gap-1">
        {items.map((item) => (
          <li key={item.href}>
            <NavLink
              className={({ isActive }) =>
                [
                  "block rounded-md px-3 py-2 text-sm font-medium outline-none focus:ring-2 focus:ring-teal-700",
                  isActive
                    ? "bg-teal-700 text-white"
                    : "text-slate-700 hover:bg-slate-100 hover:text-slate-950",
                ].join(" ")
              }
              end={item.href === "/"}
              onClick={onNavigate}
              to={item.href}
            >
              {item.label}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  );
}

function NotFoundPage() {
  return (
    <PageShell title="Page not found" kicker="404">
      <div className="rounded-lg border border-slate-200 bg-white p-6 shadow-sm">
        <p className="text-slate-700">The page you requested is not part of BD25 Crowd Insights.</p>
        <Link
          className="mt-4 inline-flex rounded-md bg-teal-700 px-4 py-2 font-semibold text-white outline-none hover:bg-teal-800 focus:ring-2 focus:ring-teal-700 focus:ring-offset-2"
          to="/"
        >
          Return to dashboard
        </Link>
      </div>
    </PageShell>
  );
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/"
        element={
          <ProtectedRoute allowedRoles={["viewer"]}>
            <Dashboard />
          </ProtectedRoute>
        }
      />
      <Route
        path="/explore"
        element={
          <ProtectedRoute allowedRoles={["viewer"]}>
            <DataExplorer />
          </ProtectedRoute>
        }
      />
      <Route
        path="/events"
        element={
          <ProtectedRoute allowedRoles={["analyst"]}>
            <EventAnalysis />
          </ProtectedRoute>
        }
      />
      <Route
        path="/import"
        element={
          <ProtectedRoute allowedRoles={["analyst"]}>
            <SimplePage
              title="Import Data"
              kicker="CSV validation"
              body="Validate Bradford footfall CSV files, review row-level issues and import permitted records transactionally."
            />
          </ProtectedRoute>
        }
      />
      <Route
        path="/reports"
        element={
          <ProtectedRoute allowedRoles={["analyst"]}>
            <Reports />
          </ProtectedRoute>
        }
      />
      <Route
        path="/administration"
        element={
          <ProtectedRoute allowedRoles={["administrator"]}>
            <SimplePage
              title="Administration"
              kicker="System governance"
              body="Manage users, roles and audit-log access while keeping API-side permissions authoritative."
            />
          </ProtectedRoute>
        }
      />
      <Route
        path="/help"
        element={
          <ProtectedRoute allowedRoles={["viewer"]}>
            <SimplePage
              title="Help"
              kicker="About BD25 Crowd Insights"
              body="This application supports the individual supplementary assessment by importing, validating, analysing and reporting Bradford city-centre footfall data."
            />
          </ProtectedRoute>
        }
      />
      <Route
        path="*"
        element={
          <ProtectedRoute allowedRoles={["viewer"]}>
            <NotFoundPage />
          </ProtectedRoute>
        }
      />
    </Routes>
  );
}

export function App() {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            refetchOnWindowFocus: false,
          },
        },
      }),
  );

  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </QueryClientProvider>
  );
}
