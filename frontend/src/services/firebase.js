// Optional Firebase Authentication (Project Guide: "Optional - Authentication").
// When VITE_AUTH_ENABLED is not "true" the app runs in single-user demo mode.
import { initializeApp } from 'firebase/app'
import {
  getAuth, onAuthStateChanged, signInWithEmailAndPassword,
  createUserWithEmailAndPassword, signOut,
} from 'firebase/auth'

const cfg = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
  appId: import.meta.env.VITE_FIREBASE_APP_ID,
}

export const authEnabled = import.meta.env.VITE_AUTH_ENABLED === 'true' && Boolean(cfg.apiKey)
const auth = authEnabled ? getAuth(initializeApp(cfg)) : null

export const watchUser = (cb) => (auth ? onAuthStateChanged(auth, cb) : (cb(null), () => {}))
export const signIn = (email, pw) => signInWithEmailAndPassword(auth, email, pw)
export const signUp = (email, pw) => createUserWithEmailAndPassword(auth, email, pw)
export const logOut = () => signOut(auth)
export const getIdToken = async () => (auth?.currentUser ? auth.currentUser.getIdToken() : null)
