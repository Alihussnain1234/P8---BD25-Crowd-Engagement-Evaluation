import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ReactNode, useMemo, useState } from "react";

import { ApiError, fetchCurrentUser, loginWithPassword, logoutSession } from "./api/client";
import { AuthContext, AuthContextValue } from "./auth-context";

function isUnauthenticated(error: unknown): boolean {
  return error instanceof ApiError && error.status === 401;
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [hadAuthenticatedSession, setHadAuthenticatedSession] = useState(false);
  const [sessionExpired, setSessionExpired] = useState(false);

  const currentUserQuery = useQuery({
    queryKey: ["auth", "me"],
    queryFn: async () => {
      try {
        const user = await fetchCurrentUser();
        setHadAuthenticatedSession(true);
        setSessionExpired(false);
        return user;
      } catch (error) {
        if (isUnauthenticated(error)) {
          if (hadAuthenticatedSession) {
            setSessionExpired(true);
          }
          return null;
        }
        throw error;
      }
    },
    retry: false,
  });

  const loginMutation = useMutation({
    mutationFn: ({ email, password }: { email: string; password: string }) =>
      loginWithPassword(email, password),
    onSuccess: (response) => {
      queryClient.setQueryData(["auth", "me"], response.user);
      setHadAuthenticatedSession(true);
      setSessionExpired(false);
    },
  });

  const logoutMutation = useMutation({
    mutationFn: logoutSession,
    onSettled: () => {
      queryClient.setQueryData(["auth", "me"], null);
      setHadAuthenticatedSession(false);
      setSessionExpired(false);
    },
  });

  const value = useMemo<AuthContextValue>(
    () => ({
      user: currentUserQuery.data ?? null,
      isLoading: currentUserQuery.isLoading,
      isAuthenticated: Boolean(currentUserQuery.data),
      sessionExpired,
      login: async (email, password) => {
        await loginMutation.mutateAsync({ email, password });
      },
      logout: async () => {
        await logoutMutation.mutateAsync();
      },
      refreshUser: currentUserQuery.refetch,
    }),
    [
      currentUserQuery.data,
      currentUserQuery.isLoading,
      currentUserQuery.refetch,
      loginMutation,
      logoutMutation,
      sessionExpired,
    ],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
