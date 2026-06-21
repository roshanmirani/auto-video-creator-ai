"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { getToken } from "@/lib/api-client";
import { useAuthStore } from "@/lib/auth-store";

export function useRequireAuth() {
  const router = useRouter();
  const { user, isHydrated, hydrate } = useAuthStore();

  useEffect(() => {
    hydrate();
  }, [hydrate]);

  useEffect(() => {
    if (!isHydrated) return;
    const token = getToken();
    if (!token || !user) {
      router.replace("/login");
    }
  }, [isHydrated, user, router]);

  return { user, isReady: isHydrated && !!user };
}
