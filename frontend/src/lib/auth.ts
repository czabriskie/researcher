import { Amplify } from 'aws-amplify'
import {
  signInWithRedirect,
  signOut as amplifySignOut,
  fetchAuthSession,
  getCurrentUser as amplifyGetCurrentUser,
} from 'aws-amplify/auth'
import awsExports from '../aws-exports'

export function configureAmplify(): void {
  Amplify.configure(awsExports)
}

export async function signIn(): Promise<void> {
  await signInWithRedirect()
}

export async function signOut(): Promise<void> {
  await amplifySignOut()
}

export async function getCurrentUser(): Promise<{
  username: string
  email: string | undefined
} | null> {
  try {
    const user = await amplifyGetCurrentUser()
    const session = await fetchAuthSession()
    const email = (session.tokens?.idToken?.payload?.email as string) ?? undefined
    return { username: user.username, email }
  } catch {
    return null
  }
}

export async function getAccessToken(): Promise<string> {
  const session = await fetchAuthSession()
  const token = session.tokens?.accessToken?.toString()
  if (!token) throw new Error('No access token available')
  return token
}
