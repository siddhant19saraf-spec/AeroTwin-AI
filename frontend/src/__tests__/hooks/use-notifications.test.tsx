import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { renderHook, waitFor } from '@testing-library/react';

import { useNotifications, useNotificationCount } from '@/hooks/use-notifications';

function createWrapper() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return function Wrapper({ children }: { children: React.ReactNode }) {
    return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
  };
}

describe('useNotifications', () => {
  it('returns seeded notifications on success', async () => {
    const { result } = renderHook(() => useNotifications(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data).toBeDefined();
    expect(result.current.data!.length).toBeGreaterThan(0);
    expect(result.current.data![0].title).toBe('Mission Complete');
  });

  it('counts unread notifications', async () => {
    const { result } = renderHook(() => useNotificationCount(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current).toBeGreaterThan(0));
    expect(result.current).toBe(11);
  });
});
