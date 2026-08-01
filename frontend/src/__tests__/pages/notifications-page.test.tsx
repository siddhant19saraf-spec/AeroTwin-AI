import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react';

import NotificationsPage from '@/app/(dashboard)/notifications/page';

function renderWithProviders(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(<QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>);
}

describe('NotificationsPage', () => {
  it('renders without crashing', () => {
    renderWithProviders(<NotificationsPage />);
  });

  it('displays notifications title', () => {
    renderWithProviders(<NotificationsPage />);
    expect(screen.getByText(/notification/i)).toBeInTheDocument();
  });
});
