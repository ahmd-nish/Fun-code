import {
  createUserWithEmailAndPassword,
  signInWithEmailAndPassword,
  signInWithPopup,
  signOut as firebaseSignOut,
  updateProfile,
} from 'firebase/auth'
import { auth, googleProvider } from '@/lib/firebase'
import { api } from '@/lib/axios'

export interface AuthUser {
  firebase_uid: string
  email: string
  full_name: string | null
  role: string
}

/** Sign in with email/password and sync user to our backend. */
export async function signInWithEmail(email: string, password: string): Promise<AuthUser> {
  const cred = await signInWithEmailAndPassword(auth, email, password)
  const token = await cred.user.getIdToken()
  return syncUser(token)
}

/** Sign in with Google popup and sync user to our backend. */
export async function signInWithGoogle(): Promise<AuthUser> {
  const cred = await signInWithPopup(auth, googleProvider)
  const token = await cred.user.getIdToken()
  return syncUser(token)
}

/** Register with email/password, optionally set displayName, sync to backend. */
export async function signUp(email: string, password: string, fullName?: string): Promise<AuthUser> {
  const cred = await createUserWithEmailAndPassword(auth, email, password)
  if (fullName) {
    await updateProfile(cred.user, { displayName: fullName })
  }
  const token = await cred.user.getIdToken()
  return syncUser(token)
}

/** Sign out from Firebase. */
export async function signOut(): Promise<void> {
  await firebaseSignOut(auth)
}

/** POST /api/v1/auth/firebase-sync — upsert our User row from Firebase token. */
async function syncUser(token: string): Promise<AuthUser> {
  const response = await api.post<AuthUser>(
    '/api/v1/auth/firebase-sync',
    {},
    { headers: { Authorization: `Bearer ${token}` } },
  )
  return response.data
}
