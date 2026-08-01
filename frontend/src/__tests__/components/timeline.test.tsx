import { render, screen } from '@testing-library/react';

import { Timeline } from '@/components/shared/timeline';

describe('Timeline', () => {
  const events = [
    { id: '1', title: 'Inspection Started', description: 'Visual inspection of Tower A', timestamp: '2026-07-25T10:00:00Z' },
    { id: '2', title: 'Defect Found', description: 'Crack detected on rotor blade', timestamp: '2026-07-25T10:30:00Z' },
  ];

  it('renders timeline events', () => {
    render(<Timeline events={events} />);
    expect(screen.getByText('Inspection Started')).toBeInTheDocument();
    expect(screen.getByText('Defect Found')).toBeInTheDocument();
  });

  it('renders with empty events', () => {
    render(<Timeline events={[]} />);
    expect(screen.getByText('No timeline events')).toBeInTheDocument();
  });
});
