import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { renderHook, waitFor } from '@testing-library/react';

import { usePredictConfig, usePredictors } from '@/hooks/use-predictions';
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

describe('usePredictions', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('returns prediction config on success', async () => {
    const mockConfig = { component: 'anchor_bolts', horizons: [30, 90, 180] };
    (apiClient.get as ReturnType<typeof vi.fn>).mockResolvedValue({ data: mockConfig });

    const { result } = renderHook(() => usePredictConfig(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data).toEqual(mockConfig);
  });

  it('returns predictors list on success', async () => {
    const mockPredictors = ['random_forest', 'xgboost', 'lightgbm'];
    (apiClient.get as ReturnType<typeof vi.fn>).mockResolvedValue({ data: mockPredictors });

    const { result } = renderHook(() => usePredictors(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data).toEqual(mockPredictors);
  });

  it('returns error on failure', async () => {
    (apiClient.get as ReturnType<typeof vi.fn>).mockRejectedValue(new Error('API error'));

    const { result } = renderHook(() => usePredictConfig(), { wrapper: createWrapper() });

    await waitFor(() => expect(result.current.isError).toBe(true));
    expect(result.current.error).toBeDefined();
  });
});
