import { useMutation } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { signInWithEmail, signInWithGoogle, signUp, signOut } from './api'
import { useAuthStore } from '@/store/authStore'

export function useLogin() {
  const navigate = useNavigate()
  return useMutation({
    mutationFn: ({ email, password }: { email: string; password: string }) =>
      signInWithEmail(email, password),
    onSuccess: () => navigate('/dashboard'),
  })
}

export function useGoogleLogin() {
  const navigate = useNavigate()
  return useMutation({
    mutationFn: () => signInWithGoogle(),
    onSuccess: () => navigate('/dashboard'),
  })
}

export function useRegister() {
  const navigate = useNavigate()
  return useMutation({
    mutationFn: ({ email, password, fullName }: { email: string; password: string; fullName?: string }) =>
      signUp(email, password, fullName),
    onSuccess: () => navigate('/dashboard'),
  })
}

export function useLogout() {
  const navigate = useNavigate()
  const logout = useAuthStore((s) => s.logout)
  return useMutation({
    mutationFn: signOut,
    onSuccess: () => {
      logout()
      navigate('/login')
    },
  })
}
