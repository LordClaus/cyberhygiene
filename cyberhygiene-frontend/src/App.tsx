import { useAuth } from './hooks/useAuth';
import Layout from './components/shared/Layout';
import LoginPage from './pages/Login';
import Dashboard from './pages/Dashboard';

export default function App() {
  const { user, isLoading, isAuthenticated, login, register, logout } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-700 to-indigo-800
                      flex items-center justify-center">
        <div className="text-center text-white">
          <div className="w-12 h-12 border-4 border-white/30 border-t-white
                          rounded-full animate-spin mx-auto mb-4" />
          <p className="text-blue-200 text-sm">Завантаження...</p>
        </div>
      </div>
    );
  }

  if (!isAuthenticated || !user) {
    return <LoginPage onLogin={login} onRegister={register} />;
  }

  return (
    <Layout user={user} onLogout={logout} currentPage="dashboard">
      <Dashboard user={user} />
    </Layout>
  );
}