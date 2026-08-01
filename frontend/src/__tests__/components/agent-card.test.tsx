import { render, screen } from '@testing-library/react';

import { AgentCard } from '@/components/shared/agent-card';

describe('AgentCard', () => {
  it('renders agent name and status', () => {
    render(<AgentCard name="Inspector AI" status="running" />);
    expect(screen.getByText('Inspector AI')).toBeInTheDocument();
    expect(screen.getByText('Running')).toBeInTheDocument();
  });

  it('renders model and tools', () => {
    render(
      <AgentCard name="Inspector AI" status="completed" model="gemini-2.0-flash" tools={['vision', 'ocr']} />,
    );
    expect(screen.getByText('gemini-2.0-flash')).toBeInTheDocument();
    expect(screen.getByText('vision')).toBeInTheDocument();
    expect(screen.getByText('ocr')).toBeInTheDocument();
  });
});
