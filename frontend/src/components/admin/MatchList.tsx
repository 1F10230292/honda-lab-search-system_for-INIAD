import type {MatchView, Picks} from '../../api/intakeTypes';
import {doubledTargets} from '../../hooks/intakeLogic';

type MatchListProps = {
  match: MatchView;
  picks: Picks;
  onPick: (key: string, target: string) => void;
};

/**
 * 論文ファイルの登録先を確かめる一覧（F-A28）。PDF 名、#、学籍番号を並べて出す。
 * 学籍番号と # を出してよい、決まった場所の 1 つ。
 */
export function MatchList({match, picks, onPick}: MatchListProps) {
  const doubled = doubledTargets(picks);
  const byKey = new Map(match.targets.map(target => [target.key, target]));
  return (
    <div className="match">
      <table className="match__table">
        <thead>
          <tr>
            <th>PDF 名</th>
            <th>登録先</th>
            <th>#</th>
            <th>学籍番号</th>
            <th>自動の判定</th>
          </tr>
        </thead>
        <tbody>
          {match.files.map(file => {
            const picked = picks[String(file.key)] ?? '';
            const target = byKey.get(picked);
            return (
              <tr key={file.key}>
                <td className="match__name">{file.name}</td>
                <td>
                  <select
                    className="field__input"
                    aria-label={`${file.name} の登録先`}
                    aria-invalid={doubled.has(picked)}
                    value={picked}
                    onChange={event => onPick(String(file.key), event.target.value)}
                  >
                    <option value="">登録しない</option>
                    {match.targets.map(item => (
                      <option key={item.key} value={item.key}>
                        {item.title}
                      </option>
                    ))}
                  </select>
                  {doubled.has(picked) && (
                    <p className="message__error">
                      同じ卒論に、2 つのファイルが割り当てられています。
                    </p>
                  )}
                </td>
                <td className="match__id">{target?.csv_no ?? ''}</td>
                <td className="match__id">{target?.student_id ?? ''}</td>
                <td className="match__note">{file.note}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
