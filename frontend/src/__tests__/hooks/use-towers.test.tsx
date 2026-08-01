import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { renderHook, waitFor } from '@testing-library/react';

import { useTowers } from '@/hooks/use-towers';
import { apiClient } from '@/lib/api-client';

vi.mock('@/lib/api-client', () => ({
  apiClient: {
    get: vi.fn(),
  },
}));

function createWrapper() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return function Wrapper({ children }: { children: React.ReactNode }) {
    return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
  };
}

describe('useTowers', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('returns towers on success', async () => {
    const mockTowers = [{ id: '1', name: 'Tower A' }];
    (apiClient.get as ReturnType<typeof vi.fn>).mockResolvedValue({
      data: { items: mockTowers, total: 1 },
    });

    const { result } = renderHook(() => useTowers(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.items).toEqual(mockTowers);
    expect(result.current.data?.total).toBe(1);
  });

  it('returns error on failure', async () => {
    (apiClient.get as ReturnType<typeof vi.fn>).mockRejectedValue(new Error('Network error'));

    const { result } = renderHook(() => useTowers(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.isError).toBe(true));
    expect(result.current.error).toBeDefined();
  });

  it('starts in loading state', () => {
    (apiClient.get as ReturnType<typeof vi.fn>).mockReturnValue(new Promise(() => {}));

    const { result } = renderHook(() => useTowers(), { wrapper: createWrapper() });
    expect(result.current.isLoading).toBe(true);
  });
});
