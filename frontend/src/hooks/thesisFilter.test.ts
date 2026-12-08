import {describe, expect, it} from 'vitest';
import type {AdminThesis} from '../api/adminDataTypes';
import {filterTheses, sizeText} from './thesisFilter';

function thesis(id: string, changes: Partial<AdminThesis> = {}): AdminThesis {
  return {
    id,
    title: `卒論 ${id}`,
    title_en: '',
    abstract: '',
    summary: '要点',
    project: '',
    folder_url: '',
    paper_url: '',
    restricted: false,
    status: 'approved',
    updated_at: '',
    paper: null,
    ...changes,
  };
}

describe('filterTheses', () => {
  const paper = {size: 10, updated: '', needs_reupload: false, pages: null};
  const list = [
    thesis('T001', {title: '量子計算の研究', paper}),
    thesis('T002', {summary: ' ', project: 'IoT'}),
    thesis('T003', {status: 'pending'}),
  ];

  it('narrows by words in the title, number or project', () => {
    expect(filterTheses(list, 'all', '量子').map(t => t.id)).toEqual(['T001']);
    expect(filterTheses(list, 'all', 't002 iot').map(t => t.id)).toEqual(['T002']);
    expect(filterTheses(list, 'all', '  ')).toHaveLength(3);
  });

  it('narrows by state', () => {
    expect(filterTheses(list, 'approved', '').map(t => t.id)).toEqual(['T001', 'T002']);
    expect(filterTheses(list, 'waiting', '').map(t => t.id)).toEqual(['T003']);
    expect(filterTheses(list, 'no_summary', '').map(t => t.id)).toEqual(['T002']);
    expect(filterTheses(list, 'no_paper', '').map(t => t.id)).toEqual(['T002', 'T003']);
  });
});

describe('sizeText', () => {
  it('shows KB and MB', () => {
    expect(sizeText(500)).toBe('1 KB');
    expect(sizeText(2048)).toBe('2 KB');
    expect(sizeText(3 * 1024 * 1024)).toBe('3.0 MB');
  });
});
