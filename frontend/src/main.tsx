import '@fontsource/noto-sans-jp/400.css';
import '@fontsource/noto-sans-jp/500.css';
import '@fontsource/noto-sans-jp/700.css';
import {StrictMode} from 'react';
import {createRoot} from 'react-dom/client';
import {AdminPage} from './pages/AdminPage';
import {StudentPage} from './pages/StudentPage';
import './styles/tokens.css';
import './styles/ui.css';
import './styles/layout.css';
import './styles/chat.css';
import './styles/results.css';
import './styles/student.css';
import './styles/paperchat.css';
import './styles/papertip.css';
import './styles/history.css';
import './styles/admin.css';
import './styles/admindata.css';
import './styles/intake.css';

const root = document.getElementById('root');
if (root === null) throw new Error('#root が見つからない');
createRoot(root).render(
  <StrictMode>
    {window.location.pathname.startsWith('/admin') ? <AdminPage /> : <StudentPage />}
  </StrictMode>,
);
