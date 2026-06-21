"use client";

import { create } from "zustand";
import { clearToken, setToken } from "@/lib/api-client";
import type { User } from "@/types";

interface AuthState {
  user: User | null;
  isHydrated: boolean;
  setUser: (user: User | null) => void;
  login: (token: string, user: User) => void;
  logout: () => void;
  hydrate: () => void;
}

const USER_KEY = "avc_user";

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isHydrated: false,

  setUser: (user) => set({ user }),

  login: (token, user) => {
    setToken(token);
    if (typeof window !== "undefined") {
      window.localStorage.setItem(USER_KEY, JSON.stringify(user));
    }
    set({ user });
  },

  logout: () => {
    clearToken();
    if (typeof window !== "undefined") {
      window.localStorage.removeItem(USER_KEY);
    }
    set({ user: null });
  },

  hydrate: () => {
    if (typeof window === "undefined") return;
    const raw = window.localStorage.getItem(USER_KEY);
    if (raw) {
      try {
        set({ user: JSON.parse(raw), isHydrated: true });
        return;
      } catch {
        // fall through
      }
    }
    set({ isHydrated: true });
  },
}));
