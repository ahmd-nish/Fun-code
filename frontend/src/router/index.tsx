import { createBrowserRouter, Navigate } from 'react-router-dom'
import { lazy, Suspense } from 'react'

// Lazy-loaded pages
const LoginPage = lazy(() => import('@/features/auth/pages/LoginPage'))
const RegisterPage = lazy(() => import('@/features/auth/pages/RegisterPage'))
const DashboardPage = lazy(() => import('@/features/dashboard/pages/DashboardPage'))
const InterviewPage = lazy(() => import('@/features/interview/pages/InterviewPage'))
const ReportPage = lazy(() => import('@/features/interview/pages/ReportPage'))

// Guards
import { AuthGuard } from '@/features/auth/components/AuthGuard'

export const router = createBrowserRouter([
  {
    path: '/',
    element: <Navigate to="/dashboard" replace />,
  },
  {
    path: '/login',
    element: (
      <Suspense fallback={<div className="flex h-screen items-center justify-center">Loading...</div>}>
        <LoginPage />
      </Suspense>
    ),
  },
  {
    path: '/register',
    element: (
      <Suspense fallback={<div className="flex h-screen items-center justify-center">Loading...</div>}>
        <RegisterPage />
      </Suspense>
    ),
  },
  {
    path: '/dashboard',
    element: (
      <AuthGuard>
        <Suspense fallback={<div className="flex h-screen items-center justify-center">Loading...</div>}>
          <DashboardPage />
        </Suspense>
      </AuthGuard>
    ),
  },
  {
    path: '/interview/:problemSlug',
    element: (
      <AuthGuard>
        <Suspense fallback={<div className="flex h-screen items-center justify-center bg-[#1a1a1a] text-white">Loading...</div>}>
          <InterviewPage />
        </Suspense>
      </AuthGuard>
    ),
  },
  {
    path: '/report/:sessionId',
    element: (
      <AuthGuard>
        <Suspense fallback={<div className="flex h-screen items-center justify-center bg-[#111] text-white">Loading...</div>}>
          <ReportPage />
        </Suspense>
      </AuthGuard>
    ),
  },
])
