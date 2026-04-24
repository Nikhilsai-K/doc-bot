import { beforeEach, describe, expect, it } from 'vitest';

import { useSidebar } from '../lib/store';

describe('sidebar store', () => {
  beforeEach(() => {
    useSidebar.setState({ messages: [], error: null, document: null, ingesting: false });
  });

  it('appends a user message', () => {
    const id = useSidebar.getState().appendUser('hello');
    const msgs = useSidebar.getState().messages;
    expect(msgs).toHaveLength(1);
    expect(msgs[0].role).toBe('user');
    expect(msgs[0].id).toBe(id);
  });

  it('streams assistant deltas', () => {
    const id = 'a1';
    useSidebar.getState().startAssistant(id);
    useSidebar.getState().appendAssistantDelta(id, 'Hel');
    useSidebar.getState().appendAssistantDelta(id, 'lo');
    useSidebar.getState().finishAssistant(id);
    const m = useSidebar.getState().messages[0];
    expect(m.content).toBe('Hello');
    expect(m.streaming).toBe(false);
  });

  it('attaches citations', () => {
    const id = 'a2';
    useSidebar.getState().startAssistant(id);
    useSidebar
      .getState()
      .addCitation(id, { chunk_id: 'x', page: 3, paragraph: 1, quoted_text: 'q' });
    expect(useSidebar.getState().messages[0].citations[0].page).toBe(3);
  });
});
