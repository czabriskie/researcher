import { signIn } from '../lib/auth'

export default function LoginPage() {
  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center px-4">
      <div className="bg-white rounded-xl shadow-md p-8 w-full max-w-sm text-center">
        <h1 className="text-3xl font-bold text-indigo-600 mb-2">Researcher</h1>
        <p className="text-gray-500 mb-8 text-sm">Equipment Loan Lead Discovery</p>
        <button
          onClick={() => void signIn()}
          className="w-full px-4 py-2 rounded-md font-medium transition-colors bg-indigo-600 hover:bg-indigo-700 text-white text-sm"
        >
          Sign In
        </button>
      </div>
    </div>
  )
}
