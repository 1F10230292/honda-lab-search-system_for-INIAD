import type {ConditionRow, RecentQuestion} from '../../api/usageTypes';

const CONDITION_COLUMNS: {key: keyof ConditionRow; label: string}[] = [
  {key: 'label', label: '条件の名前'},
  {key: 'version', label: '版'},
  {key: 'answer_mode', label: '方式'},
  {key: 'retriever', label: '検索器'},
  {key: 'turns', label: '質問'},
  {key: 'errors', label: 'エラー'},
  {key: 'no_hit', label: '該当なし'},
  {key: 'good', label: '良い'},
  {key: 'bad', label: '良くない'},
  {key: 'reads', label: '読む'},
  {key: 'downloads', label: 'DL'},
  {key: 'chats', label: 'AI と話す'},
  {key: 'median_seconds', label: '秒（中央値）'},
  {key: 'tokens', label: 'トークン'},
];

/** 条件ごとの集計（F-A61）。 */
export function ConditionTable({rows}: {rows: ConditionRow[]}) {
  if (rows.length === 0) return <p className="intake__text">まだ、記録がありません。</p>;
  return (
    <div className="match">
      <table className="match__table">
        <thead>
          <tr>
            {CONDITION_COLUMNS.map(column => (
              <th key={column.key}>{column.label}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map(row => (
            <tr key={`${row.label}|${row.version}|${row.answer_mode}|${row.retriever}`}>
              {CONDITION_COLUMNS.map(column => (
                <td key={column.key}>{row[column.key] === '' ? '（なし）' : row[column.key]}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** 最近の質問（F-A60）。 */
export function RecentTable({rows}: {rows: RecentQuestion[]}) {
  if (rows.length === 0) return <p className="intake__text">まだ、質問がありません。</p>;
  return (
    <div className="match">
      <table className="match__table">
        <thead>
          <tr>
            <th>日時</th>
            <th>質問</th>
            <th>方式</th>
            <th>出した卒論</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(row => (
            <tr key={`${row.time}|${row.question}`}>
              <td className="match__id">{row.time.slice(0, 16).replace('T', ' ')}</td>
              <td>{row.question}</td>
              <td>{row.answer_mode}</td>
              <td>{row.error ? 'エラー' : `${row.shown} 件`}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
