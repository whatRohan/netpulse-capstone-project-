import { useEffect, useRef, useState, type ReactNode } from 'react'
import { apiRequest, setAccessToken, type User } from './api'
import { AuthContext } from './auth-context'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const generation = useRef(0)

  function logout() {
    generation.current += 1
    setAccessToken(null)
    setUser(null)
  }

  useEffect(() => {
    function unauthorized() {
      generation.current += 1
      setAccessToken(null)
      setUser(null)
    }
    window.addEventListener('netpulse:unauthorized', unauthorized)
    return () => {
      window.removeEventListener('netpulse:unauthorized', unauthorized)
      generation.current += 1
      setAccessToken(null)
    }
  }, [])

  async function login(username: string, password: string) {
    const attempt = ++generation.current
    try {
      const token = await apiRequest<{ access_token: string }>('/auth/login', {
        method: 'POST', body: JSON.stringify({ username, password }),
      }, false)
      if (attempt !== generation.current) return
      setAccessToken(token.access_token)
      const profile = await apiRequest<User>('/auth/me')
      if (attempt === generation.current) setUser(profile)
    } catch (error) {
      if (attempt === generation.current) setAccessToken(null)
      throw error
    }
  }

  return <AuthContext.Provider value={{ user, login, logout }}>{children}</AuthContext.Provider>
}
