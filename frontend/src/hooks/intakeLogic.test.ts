import {describe, expect, it} from 'vitest';
import type {IntakeRow, MatchView} from '../api/intakeTypes';
import {
  autoPicks,
  doubledTargets,
  previousStep,
  stepIndex,
  summarize,
  withPick,
} from './intakeLogic';

function row(changes: Partial<IntakeRow>): IntakeRow {
  return {
    index: 0,
    action: 'new',
    target_id: '',
    has_paper: false,
    title: '題',
    folder_url: '',
    restricted: false,
    abstract: '',
    summary: '',
    ...changes,
  };
}

describe('intake steps', () => {
  it('goes back one screen at a time', () => {
    expect(previousStep('confirm')).toBe('papers');
    expect(previousStep('papers')).toBe('review');
    expect(previousStep('urls')).toBe('csv');
    expect(previousStep('csv')).toBe('csv');
    expect(stepIndex('urls')).toBe(stepIndex('review'));
  });
});

describe('picks', () => {
  const match: MatchView = {
    files: [
      {key: 1, name: 'a.pdf', size: 1, auto: 'R0', note: ''},
      {key: 2, name: 'b.pdf', size: 1, auto: null, note: ''},
    ],
    targets: [],
  };

  it('starts from the automatic match and leaves unknown files out', () => {
    expect(autoPicks(match)).toEqual({'1': 'R0'});
  });

  it('finds targets that have two files', () => {
    expect([...doubledTargets({'1': 'R0', '2': 'R0', '3': 'R1'})]).toEqual(['R0']);
    expect(doubledTargets({'1': 'R0', '2': 'R1'}).size).toBe(0);
  });

  it('changes one pick without touching the others', () => {
    expect(withPick({'1': 'R0'}, '2', 'R1')).toEqual({'1': 'R0', '2': 'R1'});
    expect(withPick({'1': 'R0', '2': 'R1'}, '1', '')).toEqual({'2': 'R1'});
  });

  it('counts what will be published', () => {
    const rows = [row({}), row({action: 'update', restricted: true})];
    expect(summarize(rows, {'1': 'R0'})).toEqual({added: 1, updated: 1, restricted: 1, papers: 1});
  });
});
