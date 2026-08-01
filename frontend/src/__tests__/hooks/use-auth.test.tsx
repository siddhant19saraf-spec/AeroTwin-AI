import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { renderHook, act } from '@testing-library/react';

import { useAuth } from '@/hooks/use-auth';

function createWrapper() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return function Wrapper({ children }: { children: React.ReactNode }) {
    return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
  };
}

describe('useAuth', () => {
  beforeEach(() => {
    sessionStorage.clear();
  });

  it('returns unauthenticated by default', () => {
    const { result } = renderHook(() => useAuth(), { wrapper: createWrapper() });
    expect(result.current.isAuthenticated).toBe(false);
    expect(result.current.user).toBeNull();
  });

  it('logout clears session tokens and flags', () => {
    sessionStorage.setItem('access_token', 'test-token');
    const { result } = renderHook(() => useAuth(), { wrapper: createWrapper() });
    act(() => {
      result.current.logout();
    });
    expect(result.current.isAuthenticated).toBe(false);
    expect(sessionStorage.getItem('access_token')).toBeNull();
  });

  it('hasRole denies access without a user', () => {
    const { result } = renderHook(() => useAuth(), { wrapper: createWrapper() });
    expect(result.current.hasRole(['admin'])).toBe(false);
    expect(result.current.hasRole(['viewer', 'admin'])).toBe(false);
  });
});
