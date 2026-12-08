import {useState, type FormEvent} from 'react';
import type {AdminThesis, ThesisEdit} from '../../api/adminDataTypes';
import {Button} from '../ui/Button';
import {Checkbox} from '../ui/Checkbox';
import {TextArea} from '../ui/TextArea';
import {TextInput} from '../ui/TextInput';

type ThesisEditFormProps = {
  thesis: AdminThesis;
  onSave: (changes: ThesisEdit) => void;
};

function valuesOf(thesis: AdminThesis): ThesisEdit {
  const {title, project, folder_url, paper_url, restricted, abstract, summary} = thesis;
  return {
    title,
    project,
    folder_url,
    paper_url,
    restricted,
    abstract,
    summary,
  };
}

/** 卒論の内容を直す欄（F-A44）。コード URL の欄は出さない。 */
export function ThesisEditForm({thesis, onSave}: ThesisEditFormProps) {
  const [values, setValues] = useState<ThesisEdit>(() => valuesOf(thesis));
  const set = (changes: Partial<ThesisEdit>) => setValues(current => ({...current, ...changes}));
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (values.title.trim() !== '') onSave(values);
  };
  return (
    <form className="dialog__form" onSubmit={submit}>
      <TextInput
        label="タイトル"
        value={values.title}
        maxLength={500}
        onChange={e => set({title: e.target.value})}
      />
      <TextInput
        label="関連プロジェクト"
        value={values.project}
        maxLength={200}
        onChange={e => set({project: e.target.value})}
      />
      <TextInput
        label="フォルダ URL"
        value={values.folder_url}
        maxLength={2000}
        onChange={e => set({folder_url: e.target.value})}
      />
      <TextInput
        label="論文 URL"
        value={values.paper_url}
        maxLength={2000}
        onChange={e => set({paper_url: e.target.value})}
      />
      <Checkbox
        label="先生に確認が必要（学生には、リンクと論文を出さない）"
        checked={values.restricted}
        onChange={e => set({restricted: e.target.checked})}
      />
      <TextArea
        label="要点"
        rows={4}
        value={values.summary}
        maxLength={20000}
        onChange={e => set({summary: e.target.value})}
      />
      <TextArea
        label="アブストラクト"
        rows={6}
        value={values.abstract}
        maxLength={20000}
        onChange={e => set({abstract: e.target.value})}
      />
      <div className="dialog__actions">
        <Button type="submit" variant="primary" disabled={values.title.trim() === ''}>
          保存する
        </Button>
      </div>
    </form>
  );
}
