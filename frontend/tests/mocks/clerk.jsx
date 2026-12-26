
import React from 'react';

// Browser tests exercise staff authentication through intercepted API responses.
const getToken = async () => null;
const clerk = { signOut: async () => {} };
export const ClerkProvider = ({ children }) => <>{children}</>;
export const useUser = () => ({ isLoaded: true, isSignedIn: false, user: null });
export const useAuth = () => ({ getToken });
export const useClerk = () => clerk;
export const SignIn = () => <div>Patient sign-in test surface</div>;
export const SignUp = () => <div>Patient registration test surface</div>;

