import {useState} from 'react';
import {deleteOrphans, deleteTheses, EXPORT_URL} from '../../api/adminDataApi';
import type {DeleteResult} from '../../api/adminDataTypes';
import {FILTERS, filterTheses, type ListFilter} from '../../hooks/thesisFilter';
import {useAdminData} from '../../hooks/useAdminData';
import {Button} from '../ui/Button';
import {TextInput} from '../ui/TextInput';
import {ConfirmDialog, type Confirmation} from './ConfirmDialog';
import {DataCounts} from './DataCounts';
import {BulkPapersDialog} from './BulkPapersDialog';
import {ThesisEditDialog} from './ThesisEditDialog';
import {ThesisList} from './ThesisList';

function deletedText(result: DeleteResult): string {
  const left = result.files_left.length;
  const note = left > 0 ? `（論文ファイル ${left} 件は、ほかで開かれていて消せませんでした）` : '';
  return `${result.deleted} 件を削除しました。${note}`;
}

/** 管理画面の「データ」：件数、卒論の一覧と絞り込み、編集、削除、CSV での保存。 */
export function DataTab() {
  const data = useAdminData();
  const [filter, setFilter] = useState<ListFilter>('all');
  const [text, setText] = useState('');
  const [selected, setSelected] = useState<ReadonlySet<string>>(new Set());
  const [editing, setEditing] = useState<string | null>(null);
  const [bulkOpen, setBulkOpen] = useState(false);
  const [confirmation, setConfirmation] = useState<Confirmation | null>(null);
  const shown = filterTheses(data.theses, filter, text);
  const orphans = data.overview?.orphan_papers ?? [];

  const toggle = (id: string) =>
    setSelected(current => {
      const next = new Set(current);
      if (!next.delete(id)) next.add(id);
      return next;
    });
  const confirmDelete = (title: string, body: string, work: () => Promise<DeleteResult>) =>
    setConfirmation({
      title,
      text: `${body}元に戻せません。`,
      label: '削除する',
      work: () => {
        setConfirmation(null);
        setSelected(new Set());
        void data.run(async () => deletedText(await work()));
      },
    });
  const ids = [...selected];

  return (
    <section aria-label="データ">
      {data.overview !== null && <DataCounts overview={data.overview} />}
      {orphans.length > 0 && (
        <p className="admin__alert">
          卒論が登録されていない番号の論文ファイルが {orphans.length} 件あります（
          {orphans.join('、')}）。
          <Button
            variant="text"
            onClick={() =>
              confirmDelete(
                '残っている論文ファイルを削除しますか',
                `${orphans.length} 件のファイルを消します。`,
                () => deleteOrphans(orphans),
              )
            }
          >
            削除する
          </Button>
        </p>
      )}
      <div className="data-tools">
        <TextInput
          label="タイトルや番号で絞り込む"
          value={text}
          maxLength={100}
          onChange={e => setText(e.target.value)}
        />
        <div className="data-tools__filters" role="group" aria-label="絞り込み">
          {FILTERS.map(item => (
            <Button
              key={item.id}
              aria-pressed={filter === item.id}
              onClick={() => setFilter(item.id)}
            >
              {item.label}
            </Button>
          ))}
        </div>
      </div>
      <div className="data-tools__line">
        <span>
          {shown.length} 件{selected.size > 0 && `（${selected.size} 件を選択中）`}
        </span>
        <Button
          variant="text"
          disabled={selected.size === 0}
          onClick={() =>
            confirmDelete(
              '選んだ卒論を削除しますか',
              `${ids.length} 件の卒論を削除します。論文ファイルも一緒に消えます。`,
              () => deleteTheses(ids),
            )
          }
        >
          選んだ卒論を削除
        </Button>
        <Button variant="text" onClick={() => setBulkOpen(true)}>
          論文ファイルをまとめて登録
        </Button>
        <a className="data-tools__link" href={EXPORT_URL} download>
          一覧を CSV で保存
        </a>
      </div>
      {data.error !== '' && (
        <p className="message__error" role="alert">
          {data.error}
        </p>
      )}
      {data.notice !== '' && (
        <p className="admin__done" role="status">
          {data.notice}
        </p>
      )}
      <ThesisList theses={shown} selected={selected} onToggle={toggle} onOpen={setEditing} />
      {bulkOpen && (
        <BulkPapersDialog
          onClose={() => setBulkOpen(false)}
          onDone={text => {
            setBulkOpen(false);
            void data.run(async () => text);
          }}
        />
      )}
      {editing !== null && (
        <ThesisEditDialog
          thesisId={editing}
          onClose={() => setEditing(null)}
          onChanged={() => void data.reload()}
          onDone={notice => {
            setEditing(null);
            void data.run(async () => notice);
          }}
        />
      )}
      {confirmation !== null && (
        <ConfirmDialog confirmation={confirmation} onCancel={() => setConfirmation(null)} />
      )}
    </section>
  );
}
