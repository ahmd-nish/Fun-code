import { create } from 'zustand'
import type { User as FirebaseUser } from 'firebase/auth'
import { onAuthStateChanged } from 'firebase/auth'
import { auth } from '@/lib/firebase'

interface AuthState {
  user: FirebaseUser | null
  idToken: string | null
  isLoading: boolean
  setUser: (user: FirebaseUser | null) => void
  setIdToken: (token: string | null) => void
  logout: () => void
  _initialized: boolean
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  idToken: null,
  isLoading: true,
  _initialized: false,

  setUser: (user) => set({ user }),
  setIdToken: (idToken) => set({ idToken }),
  logout: () => set({ user: null, idToken: null }),
}))

// Subscribe to Firebase auth state changes — runs once on app init
onAuthStateChanged(auth, async (firebaseUser) => {
  if (firebaseUser) {
    const token = await firebaseUser.getIdToken()
    useAuthStore.setState({ user: firebaseUser, idToken: token, isLoading: false, _initialized: true })
  } else {
    useAuthStore.setState({ user: null, idToken: null, isLoading: false, _initialized: true })
  }
})
