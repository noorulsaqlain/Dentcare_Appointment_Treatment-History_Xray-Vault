import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { ClerkProvider } from '@clerk/clerk-react';
import '@fontsource/inter/latin-400.css';
import '@fontsource/inter/latin-500.css';
import '@fontsource/inter/latin-600.css';
import '@fontsource/inter/latin-700.css';
import '@fontsource/dm-serif-display/latin-400.css';
import App from './App.jsx';
import { AuthProvider } from './context/AuthContext.jsx';
import './index.css';

const clerkPubKey = import.meta.env.VITE_CLERK_PUBLISHABLE_KEY;

const root = ReactDOM.createRoot(document.getElementById('root'));
if (!clerkPubKey) {
  root.render(<main className="flex min-h-screen items-center justify-center bg-dental-porcelain p-6 text-center"><div className="max-w-lg rounded-2xl border border-dental-border bg-white p-8 shadow-card"><h1 className="text-xl font-semibold text-dental-deep">Sign-in is not configured</h1><p className="mt-2 text-sm leading-6 text-dental-slate">Set the Clerk publishable key in the existing frontend environment file, then restart DentCare.</p></div></main>);
} else {
  root.render(
    <React.StrictMode>
      <ClerkProvider publishableKey={clerkPubKey}>
        <BrowserRouter>
          <AuthProvider>
            <App />
          </AuthProvider>
        </BrowserRouter>
      </ClerkProvider>
    </React.StrictMode>,
  );
}
