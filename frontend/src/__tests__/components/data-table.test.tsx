import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';

import { DataTable } from '@/components/shared/data-table';

describe('DataTable', () => {
  const columns = [
    { key: 'name', header: 'Name' },
    { key: 'status', header: 'Status' },
  ];

  const data = [
    { name: 'Tower A', status: 'active' },
    { name: 'Tower B', status: 'inactive' },
  ];

  it('renders table headers', () => {
    render(<DataTable columns={columns} data={data} />);
    expect(screen.getByText('Name')).toBeInTheDocument();
    expect(screen.getByText('Status')).toBeInTheDocument();
  });

  it('renders table rows', () => {
    render(<DataTable columns={columns} data={data} />);
    expect(screen.getByText('Tower A')).toBeInTheDocument();
    expect(screen.getByText('Tower B')).toBeInTheDocument();
  });

  it('renders empty state when no data', () => {
    render(<DataTable columns={columns} data={[]} />);
    expect(screen.getByText('No data available')).toBeInTheDocument();
  });

  it('paginates when rows exceed page size', async () => {
    const user = userEvent.setup();
    const rows = Array.from({ length: 12 }, (_, i) => ({ name: `Tower ${i}`, status: 'active' }));
    render(<DataTable columns={columns} data={rows} pageSize={5} />);

    expect(screen.getByText('Tower 0')).toBeInTheDocument();
    expect(screen.getByText('Tower 4')).toBeInTheDocument();
    expect(screen.queryByText('Tower 5')).not.toBeInTheDocument();
    expect(screen.getByText('1 / 3')).toBeInTheDocument();

    await user.click(screen.getByText('Next'));
    expect(screen.getByText('Tower 5')).toBeInTheDocument();
    expect(screen.getByText('2 / 3')).toBeInTheDocument();
  });
});
