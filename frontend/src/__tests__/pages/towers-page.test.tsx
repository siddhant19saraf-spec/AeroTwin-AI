import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react';

import TowersPage from '@/app/(dashboard)/towers/page';

function renderWithProviders(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(<QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>);
}

describe('TowersPage', () => {
  it('renders fleet overview header and stats', () => {
    renderWithProviders(<TowersPage />);
    expect(screen.getByText('Fleet Overview')).toBeInTheDocument();
    expect(screen.getByText('Total Towers')).toBeInTheDocument();
    expect(screen.getAllByText('Active').length).toBeGreaterThan(0);
    expect(screen.getAllByText('Under Maintenance').length).toBeGreaterThan(0);
  });

  it('renders tower rows from fleet data', () => {
    renderWithProviders(<TowersPage />);
    // First generated mock tower: "Tower A-100"
    expect(screen.getAllByText('Tower A-100').length).toBeGreaterThan(0);
  });

  it('filters by search input', async () => {
    const { userEvent } = await import('@testing-library/user-event');
    renderWithProviders(<TowersPage />);
    const input = screen.getByPlaceholderText('Search towers...');
    await userEvent.type(input, 'Tower Z-125');
    expect(screen.getAllByText('Tower Z-125').length).toBeGreaterThan(0);
    expect(screen.queryByText('Tower A-100')).not.toBeInTheDocument();
  });
});
