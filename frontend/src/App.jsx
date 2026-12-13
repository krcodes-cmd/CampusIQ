import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppLayout } from "./components/AppLayout";
import { LoadingState } from "./components/ui";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ThemeProvider } from "./context/ThemeContext";
import { ToastProvider } from "./context/ToastContext";

import { ForgotPasswordPage } from "./pages/ForgotPasswordPage";
import { LandingPage } from "./pages/LandingPage";
import { LoginPage } from "./pages/LoginPage";
import { RegisterCollegePage } from "./pages/RegisterCollegePage";

import { CollegeAdminDashboard } from "./pages/dashboards/CollegeAdminDashboard";
import { FacultyDashboard } from "./pages/dashboards/FacultyDashboard";
import { PlacementDashboard } from "./pages/dashboards/PlacementDashboard";
import { StudentDashboard } from "./pages/dashboards/StudentDashboard";
import { SuperAdminDashboard } from "./pages/dashboards/SuperAdminDashboard";

import { AuditLogsPage } from "./pages/admin/AuditLogsPage";
import { CollegeProfilePage } from "./pages/admin/CollegeProfilePage";
import { CollegeRequestsPage } from "./pages/admin/CollegeRequestsPage";
import { CollegesPage } from "./pages/admin/CollegesPage";
import { SystemConfigPage } from "./pages/admin/SystemConfigPage";
import { UserManagementPage } from "./pages/admin/UserManagementPage";

import { AcademicReportsPage } from "./pages/modules/AcademicReportsPage";
import { AdmissionAssistantPage } from "./pages/modules/AdmissionAssistantPage";
import { AdmissionManagementPage } from "./pages/modules/AdmissionManagementPage";
import { AttendancePage } from "./pages/modules/AttendancePage";
import { CareerRecommendationPage } from "./pages/modules/CareerRecommendationPage";
import { InterviewPrepPage } from "./pages/modules/InterviewPrepPage";
import { MarksAndAssignmentsPage } from "./pages/modules/MarksAndAssignmentsPage";
import { PerformancePredictionPage } from "./pages/modules/PerformancePredictionPage";
import { ResumeAnalyzerPage } from "./pages/modules/ResumeAnalyzerPage";
import { StudentDetailPage } from "./pages/modules/StudentDetailPage";
import { StudentsDirectoryPage } from "./pages/modules/StudentsDirectoryPage";

import { PlacementDrivesPage } from "./pages/placement/PlacementDrivesPage";
import { PlacementProfilesPage } from "./pages/placement/PlacementProfilesPage";

import { AnnouncementsPage } from "./pages/shared/AnnouncementsPage";
import { NotificationsPage } from "./pages/shared/NotificationsPage";
import { ProfileSettingsPage } from "./pages/shared/ProfileSettingsPage";

function ProtectedRoute({ allowedRoles, children }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center p-6">
        <LoadingState message="Authenticating session..." />
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to="/dashboard" replace />;
  }
  return children;
}

function DashboardRouter() {
  const { user } = useAuth();
  switch (user?.role) {
    case "super_admin":
      return <SuperAdminDashboard />;
    case "college_admin":
      return <CollegeAdminDashboard />;
    case "faculty":
      return <FacultyDashboard />;
    case "placement_officer":
      return <PlacementDashboard />;
    case "student":
      return <StudentDashboard />;
    default:
      return <Navigate to="/login" replace />;
  }
}

export default function App() {
  return (
    <ThemeProvider>
      <ToastProvider>
        <AuthProvider>
          <BrowserRouter>
            <Routes>
              {/* Public Routes */}
              <Route path="/" element={<LandingPage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register-college" element={<RegisterCollegePage />} />
              <Route path="/forgot-password" element={<ForgotPasswordPage />} />

              {/* Authenticated Application Shell */}
              <Route
                element={
                  <ProtectedRoute>
                    <AppLayout />
                  </ProtectedRoute>
                }
              >
                <Route path="/dashboard" element={<DashboardRouter />} />

                {/* Super Admin */}
                <Route path="/super-admin/college-requests" element={<ProtectedRoute allowedRoles={["super_admin"]}><CollegeRequestsPage /></ProtectedRoute>} />
                <Route path="/super-admin/colleges" element={<ProtectedRoute allowedRoles={["super_admin"]}><CollegesPage /></ProtectedRoute>} />
                <Route path="/super-admin/users" element={<ProtectedRoute allowedRoles={["super_admin"]}><UserManagementPage /></ProtectedRoute>} />
                <Route path="/super-admin/logs" element={<ProtectedRoute allowedRoles={["super_admin"]}><AuditLogsPage /></ProtectedRoute>} />
                <Route path="/super-admin/config" element={<ProtectedRoute allowedRoles={["super_admin"]}><SystemConfigPage /></ProtectedRoute>} />

                {/* College Admin */}
                <Route path="/college-admin/profile" element={<ProtectedRoute allowedRoles={["college_admin"]}><CollegeProfilePage /></ProtectedRoute>} />

                {/* Module 1: AI Admission Assistant & Workflow */}
                <Route path="/admissions/assistant" element={<ProtectedRoute allowedRoles={["student"]}><AdmissionAssistantPage /></ProtectedRoute>} />
                <Route path="/admissions/manage" element={<ProtectedRoute allowedRoles={["college_admin", "faculty"]}><AdmissionManagementPage /></ProtectedRoute>} />

                {/* Module 2: Smart Student Management */}
                <Route path="/students" element={<ProtectedRoute allowedRoles={["super_admin", "college_admin", "faculty", "placement_officer"]}><StudentsDirectoryPage /></ProtectedRoute>} />
                <Route path="/students/:id" element={<ProtectedRoute allowedRoles={["super_admin", "college_admin", "faculty", "placement_officer", "student"]}><StudentDetailPage /></ProtectedRoute>} />
                <Route path="/academics/my-record" element={<ProtectedRoute allowedRoles={["student"]}><StudentDetailPage /></ProtectedRoute>} />
                <Route path="/attendance" element={<ProtectedRoute allowedRoles={["college_admin", "faculty"]}><AttendancePage /></ProtectedRoute>} />
                <Route path="/academics/marks" element={<ProtectedRoute allowedRoles={["college_admin", "faculty"]}><MarksAndAssignmentsPage /></ProtectedRoute>} />
                <Route path="/academics/reports" element={<ProtectedRoute allowedRoles={["college_admin", "faculty"]}><AcademicReportsPage /></ProtectedRoute>} />

                {/* Module 3: ML Performance Prediction */}
                <Route path="/performance-prediction" element={<PerformancePredictionPage />} />

                {/* Module 4: AI Resume Analyzer */}
                <Route path="/resume-analyzer" element={<ProtectedRoute allowedRoles={["super_admin", "college_admin", "placement_officer", "student"]}><ResumeAnalyzerPage /></ProtectedRoute>} />

                {/* Module 5: Career Recommendation Engine */}
                <Route path="/career-recommendations" element={<ProtectedRoute allowedRoles={["super_admin", "college_admin", "placement_officer", "student"]}><CareerRecommendationPage /></ProtectedRoute>} />

                {/* Module 6: Interview Prep Assistant */}
                <Route path="/interview-prep" element={<InterviewPrepPage />} />

                {/* Placement */}
                <Route path="/placement/profiles" element={<ProtectedRoute allowedRoles={["super_admin", "college_admin", "placement_officer"]}><PlacementProfilesPage /></ProtectedRoute>} />
                <Route path="/placement/drives" element={<PlacementDrivesPage />} />

                {/* Shared */}
                <Route path="/announcements" element={<AnnouncementsPage />} />
                <Route path="/notifications" element={<NotificationsPage />} />
                <Route path="/profile" element={<ProfileSettingsPage />} />
              </Route>

              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </BrowserRouter>
        </AuthProvider>
      </ToastProvider>
    </ThemeProvider>
  );
}
