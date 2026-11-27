import { useEffect } from 'react';
import { Sidebar } from './components/Sidebar';
import { Dashboard } from './pages/Dashboard';
import { useWebSocket } from './hooks/useWebSocket';
import { useStore } from './store';
import './index.css';

function App() {
  const { connected, setConnected, theme } = useStore();
  const { send } = useWebSocket();

  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark');
  }, [theme]);

  // Send ping every 30 seconds to keep connection alive
  useEffect(() => {
    if (!connected) return;
    const interval = setInterval(() => {
      send({ type: 'ping' });
    }, 30000);
    return () => clearInterval(interval);
  }, [connected, send]);

  return (
    <div className="min-h-screen bg-dark-50">
      <Sidebar onToggle={() => useStore.getState().setSidebarOpen(!useStore.getState().sidebarOpen)} isOpen={useStore.getState().sidebarOpen} />
      <main className="transition-all duration-300">
        <Dashboard />
      </main>
    </div>
  );
}

export default App;