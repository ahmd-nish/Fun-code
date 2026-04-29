import axios from 'axios'
import { auth } from './firebase'
import { useAuthStore } from '@/store/authStore'

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
  withCredentials: true,
})

// Attach Firebase ID token to every request
api.interceptors.request.use(async (config) => {
  const { idToken } = useAuthStore.getState()
  if (idToken) {
    config.headers.Authorization = `Bearer ${idToken}`
  }
  return config
})

// On 401: force-refresh Firebase token and retry once
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config
    if (error.response?.status === 401 && !originalRequest._retry && auth.currentUser) {
      originalRequest._retry = true
      try {
        const freshToken = await auth.currentUser.getIdToken(true)
        useAuthStore.setState({ idToken: freshToken })
        originalRequest.headers.Authorization = `Bearer ${freshToken}`
        return api(originalRequest)
      } catch {
        useAuthStore.getState().logout()
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  },
)

export default api
