import { Outlet, Link, useNavigate } from 'react-router-dom'
import { signOut } from '../lib/auth'

export default function Layout() {
  const navigate = useNavigate()

  async function handleSignOut() {
    await signOut()
    navigate('/login')
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <nav className="bg-white border-b border-gray-200 shadow-sm">
        <div className="max-w-6xl mx-auto px-4 py-3 flex items-center justify-between">
          <Link to="/dashboard" className="text-xl font-bold text-indigo-600 tracking-tight">
            Researcher
          </Link>
          <button
            onClick={handleSignOut}
            className="px-4 py-2 rounded-md font-medium transition-colors bg-white hover:bg-gray-50 text-gray-700 border border-gray-300 text-sm"
          >
            Sign Out
          </button>
        </div>
      </nav>
      <main className="max-w-6xl mx-auto px-4 py-8">
        <Outlet />
      </main>
    </div>
  )
}
