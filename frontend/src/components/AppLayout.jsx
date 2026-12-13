import React, { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  Activity,
  Award,
  BarChart3,
  Bell,
  BookOpenCheck,
  Bot,
  Briefcase,
  Building2,
  CalendarCheck,
  CheckCheck,
  ClipboardList,
  Compass,
  FileCheck2,
  FileText,
  GraduationCap,
  LayoutDashboard,
  LogOut,
  Megaphone,
  Menu,
  MessageSquareCode,
  Moon,
  Settings,
  ShieldCheck,
  Sun,
  TrendingUp,
  UserCog,
  Users,
  X
} from "lucide-react";
import api from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { BrandLogo } from "./BrandLogo";

const ROLE_NAV = {
  super_admin: [
    { to: "/dashboard", label: "Platform Overview", icon: LayoutDashboard },
    { to: "/super-admin/college-requests", label: "College Approvals", icon: FileCheck2 },
    { to: "/super-admin/colleges", label: "Registered Colleges", icon: Building2 },
    { to: "/super-admin/users", label: "User Accounts", icon: Users },
    { to: "/performance-prediction", label: "ML Models & Analytics", icon: TrendingUp },
    { to: "/super-admin/logs", label: "Audit & Activity Logs", icon: Activity },
    { to: "/super-admin/config", label: "System Configuration", icon: Settings },
    { to: "/announcements", label: "Announcements", icon: Megaphone }
  ],
  college_admin: [
    { to: "/dashboard", label: "College Dashboard", icon: LayoutDashboard },
    { to: "/college-admin/profile", label: "College & Knowledge Base", icon: Building2 },
    { to: "/admissions/manage", label: "Admission Management", icon: FileCheck2 },
    { to: "/students", label: "Smart Student Records", icon: GraduationCap },
    { to: "/attendance", label: "Attendance Tracking", icon: CalendarCheck },
    { to: "/academics/marks", label: "Marks & Assignments", icon: BookOpenCheck },
    { to: "/academics/reports", label: "Academic Reports", icon: BarChart3 },
    { to: "/performance-prediction", label: "ML Risk Predictions", icon: TrendingUp },
    { to: "/placement/profiles", label: "Placement Overview", icon: Briefcase },
    { to: "/announcements", label: "Announcements", icon: Megaphone }
  ],
  faculty: [
    { to: "/dashboard", label: "Faculty Dashboard", icon: LayoutDashboard },
    { to: "/students", label: "Assigned Students", icon: GraduationCap },
    { to: "/attendance", label: "Attendance Marking", icon: CalendarCheck },
    { to: "/academics/marks", label: "Marks & Assignments", icon: BookOpenCheck },
    { to: "/admissions/manage", label: "Admission Verification", icon: FileCheck2 },
    { to: "/performance-prediction", label: "ML Risk Predictions", icon: TrendingUp },
    { to: "/academics/reports", label: "Academic Reports", icon: BarChart3 },
    { to: "/announcements", label: "Announcements", icon: Megaphone }
  ],
  placement_officer: [
    { to: "/dashboard", label: "Placement Dashboard", icon: LayoutDashboard },
    { to: "/placement/profiles", label: "Student Profiles & Resumes", icon: Users },
    { to: "/placement/drives", label: "Placement Drives", icon: Briefcase },
    { to: "/resume-analyzer", label: "Resume Analyzer View", icon: FileText },
    { to: "/career-recommendations", label: "Career Readiness", icon: Compass },
    { to: "/announcements", label: "Announcements", icon: Megaphone }
  ],
  student: [
    { to: "/dashboard", label: "Student Dashboard", icon: LayoutDashboard },
    { to: "/academics/my-record", label: "My Academics & Attendance", icon: GraduationCap },
    { to: "/admissions/assistant", label: "AI Admission Assistant", icon: Bot },
    { to: "/performance-prediction", label: "Performance Prediction", icon: TrendingUp },
    { to: "/resume-analyzer", label: "AI Resume Analyzer", icon: FileText },
    { to: "/career-recommendations", label: "Career Engine", icon: Compass },
    { to: "/interview-prep", label: "Interview Prep Assistant", icon: MessageSquareCode },
    { to: "/placement/drives", label: "Placement Drives", icon: Award },
    { to: "/announcements", label: "Announcements", icon: Megaphone }
  ]
};

export function AppLayout() {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);

  const navItems = ROLE_NAV[user?.role] || [];

  const fetchNotifications = async () => {
    try {
      const { data } = await api.get("/api/notifications");
      setNotifications(data.notifications || []);
      setUnreadCount(data.unread_count || 0);
    } catch {
      // ignore transient errors
    }
  };

  useEffect(() => {
    fetchNotifications();
    const timer = setInterval(fetchNotifications, 25000);
    return () => clearInterval(timer);
  }, [location.pathname]);

  const markRead = async (id, link) => {
    try {
      await api.patch(`/api/notifications/${id}/read`);
      fetchNotifications();
      setNotifOpen(false);
      if (link) navigate(link);
    } catch {
      // ignore
    }
  };

  const markAllRead = async () => {
    await api.patch("/api/notifications/read-all");
    fetchNotifications();
  };

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const roleLabel = user?.role?.replace(/_/g, " ") || "";

  return (
    <div className="flex min-h-screen bg-slate-50 dark:bg-[#090D16]">
      {/* Mobile backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-950/50 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-slate-200 bg-white transition-transform duration-200 lg:static lg:translate-x-0 dark:border-slate-800 dark:bg-[#0E1422] ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-100 px-5 dark:border-slate-800">
          <Link to="/dashboard" onClick={() => setSidebarOpen(false)}>
            <BrandLogo subtitle={user?.college_code ? `Tenant: ${user.college_code}` : "Central Platform"} />
          </Link>
          <button onClick={() => setSidebarOpen(false)} className="rounded-lg p-1 text-slate-400 lg:hidden">
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Tenant / Role pill */}
        <div className="mx-3 mt-4 rounded-xl border border-slate-200/80 bg-slate-50 px-3 py-2.5 dark:border-slate-800 dark:bg-slate-900/70">
          <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-indigo-600 dark:text-indigo-400">
            <ShieldCheck className="h-3.5 w-3.5" />
            <span>{roleLabel}</span>
          </div>
          <p className="mt-0.5 truncate text-xs font-medium text-slate-700 dark:text-slate-200">
            {user?.college_name || "CampusIQ Global Admin"}
          </p>
        </div>

        <nav className="mt-4 flex-1 space-y-1 overflow-y-auto px-3 pb-4">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-indigo-50 text-indigo-700 dark:bg-indigo-500/15 dark:text-indigo-300"
                      : "text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-300 dark:hover:bg-slate-800/70 dark:hover:text-white"
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span className="truncate">{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="border-t border-slate-100 p-3 dark:border-slate-800">
          <NavLink
            to="/notifications"
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) =>
              `flex items-center justify-between rounded-lg px-3 py-2 text-sm font-medium ${
                isActive
                  ? "bg-indigo-50 text-indigo-700 dark:bg-indigo-500/15 dark:text-indigo-300"
                  : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800/70"
              }`
            }
          >
            <span className="flex items-center gap-2.5">
              <Bell className="h-4 w-4" />
              Notifications
            </span>
            {unreadCount > 0 && (
              <span className="rounded-full bg-indigo-600 px-2 py-0.5 text-[11px] font-semibold text-white">
                {unreadCount}
              </span>
            )}
          </NavLink>
          <NavLink
            to="/profile"
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) =>
              `mt-1 flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium ${
                isActive
                  ? "bg-indigo-50 text-indigo-700 dark:bg-indigo-500/15 dark:text-indigo-300"
                  : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800/70"
              }`
            }
          >
            <UserCog className="h-4 w-4" />
            Profile & Security
          </NavLink>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Topbar */}
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-slate-200 bg-white/90 px-4 backdrop-blur-md sm:px-6 dark:border-slate-800 dark:bg-[#0E1422]/90">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 lg:hidden dark:text-slate-300 dark:hover:bg-slate-800"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="hidden sm:block">
              <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
                {user?.college_name ? `${user.college_name} — Isolated Tenant Workspace` : "CampusIQ Multi-College Control Plane"}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 sm:gap-3">
            {/* Theme toggle */}
            <button
              onClick={toggleTheme}
              title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
              aria-label="Toggle theme"
              className="flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 transition-colors hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
            >
              {theme === "dark" ? <Sun className="h-4 w-4 text-amber-400" /> : <Moon className="h-4 w-4" />}
            </button>

            {/* Notifications dropdown */}
            <div className="relative">
              <button
                onClick={() => setNotifOpen((o) => !o)}
                className="relative flex h-9 w-9 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
              >
                <Bell className="h-4 w-4" />
                {unreadCount > 0 && (
                  <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-indigo-600 px-1 text-[10px] font-bold text-white">
                    {unreadCount > 9 ? "9+" : unreadCount}
                  </span>
                )}
              </button>

              {notifOpen && (
                <div className="ciq-card absolute right-0 mt-2 w-80 overflow-hidden shadow-xl sm:w-96">
                  <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3 dark:border-slate-800">
                    <span className="text-sm font-semibold text-slate-900 dark:text-white">Notifications</span>
                    <div className="flex items-center gap-2">
                      {unreadCount > 0 && (
                        <button
                          onClick={markAllRead}
                          className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:underline dark:text-indigo-400"
                        >
                          <CheckCheck className="h-3.5 w-3.5" /> Mark all read
                        </button>
                      )}
                      <button onClick={() => setNotifOpen(false)} className="text-slate-400 hover:text-slate-600">
                        <X className="h-4 w-4" />
                      </button>
                    </div>
                  </div>
                  <div className="max-h-80 divide-y divide-slate-100 overflow-y-auto dark:divide-slate-800">
                    {notifications.length === 0 ? (
                      <div className="p-6 text-center text-xs text-slate-500">No notifications yet.</div>
                    ) : (
                      notifications.slice(0, 8).map((n) => (
                        <button
                          key={n.id}
                          onClick={() => markRead(n.id, n.link)}
                          className={`block w-full px-4 py-3 text-left transition-colors hover:bg-slate-50 dark:hover:bg-slate-800/60 ${
                            !n.is_read ? "bg-indigo-50/40 dark:bg-indigo-950/20" : ""
                          }`}
                        >
                          <div className="flex items-start justify-between gap-2">
                            <p className="text-xs font-semibold text-slate-900 dark:text-white">{n.title}</p>
                            {!n.is_read && <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-indigo-600" />}
                          </div>
                          <p className="mt-1 line-clamp-2 text-xs text-slate-600 dark:text-slate-300">{n.message}</p>
                        </button>
                      ))
                    )}
                  </div>
                  <Link
                    to="/notifications"
                    onClick={() => setNotifOpen(false)}
                    className="block border-t border-slate-100 bg-slate-50 py-2.5 text-center text-xs font-medium text-indigo-600 hover:underline dark:border-slate-800 dark:bg-slate-900 dark:text-indigo-400"
                  >
                    Open Notification Center
                  </Link>
                </div>
              )}
            </div>

            {/* Profile & Logout */}
            <div className="flex items-center gap-2 border-l border-slate-200 pl-3 dark:border-slate-800">
              <Link to="/profile" className="hidden text-right sm:block">
                <div className="text-xs font-semibold text-slate-900 dark:text-white">{user?.full_name}</div>
                <div className="text-[11px] capitalize text-slate-500 dark:text-slate-400">{roleLabel}</div>
              </Link>
              <button
                onClick={handleLogout}
                title="Sign out"
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
              >
                <LogOut className="h-3.5 w-3.5" />
                <span className="hidden md:inline">Logout</span>
              </button>
            </div>
          </div>
        </header>

        {/* Page Body */}
        <main className="mx-auto w-full max-w-7xl flex-1 p-4 sm:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
