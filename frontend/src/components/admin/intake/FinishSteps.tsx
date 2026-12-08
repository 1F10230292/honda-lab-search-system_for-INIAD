import {useState} from 'react';
import {doubledTargets, summarize} from '../../../hooks/intakeLogic';
import type {Intake} from '../../../hooks/useIntake';
import {Button} from '../../ui/Button';
import {Checkbox} from '../../ui/Checkbox';
import {FileButton} from '../../ui/FileButton';
import {MatchList} from '../MatchList';
import {StepButtons} from './StepParts';

/** 3. 論文を選ぶ（F-A27・F-A28）。選ばずに進んでもよい。 */
export function PapersStep({intake}: {intake: Intake}) {
  const {match} = intake;
  const blocked = doubledTargets(intake.picks).size > 0;
  return (
    <section aria-label="論文を選ぶ">
      <p className="intake__text">
        論文の PDF を、まとめて選んでください。PDF の名前が CSV の #
        と同じなら、登録先は自動で決まります。あとから「データ」でも登録できます。
      </p>
      <div className="data-tools__filters">
        <FileButton
          label="PDF を選ぶ"
          accept="application/pdf,.pdf"
          multiple
          disabled={intake.busy}
          onFiles={intake.addPapers}
        />
        {match !== null && match.files.length > 0 && (
          <Button variant="text" disabled={intake.busy} onClick={intake.clearPapers}>
            選んだ PDF をすべて外す
          </Button>
        )}
      </div>
      {intake.busy && <p className="intake__text">読み込んでいます…</p>}
      {match !== null && match.files.length > 0 && (
        <>
          <p className="intake__text">登録先を確かめてください。違うときは、選び直せます。</p>
          <MatchList match={match} picks={intake.picks} onPick={intake.pick} />
        </>
      )}
      <StepButtons
        busy={intake.busy}
        onBack={intake.back}
        nextDisabled={blocked}
        onNext={() => intake.goTo('confirm')}
      />
    </section>
  );
}

/** 4. 最終確認（F-A29）。ここで「公開する」を押すまで、データベースには書かない。 */
export function ConfirmStep({intake, hasKey}: {intake: Intake; hasKey: boolean}) {
  const [buildAfter, setBuildAfter] = useState(hasKey);
  const counts = summarize(intake.rows, intake.picks);
  const withPaper = new Set(Object.values(intake.picks));
  const items = [
    ['追加', counts.added],
    ['更新', counts.updated],
    ['先生に確認が必要', counts.restricted],
    ['論文ファイル', counts.papers],
  ] as const;
  return (
    <section aria-label="最終確認">
      <dl className="counts">
        {items.map(([label, count]) => (
          <div key={label} className="counts__item">
            <dt className="counts__label">{label}</dt>
            <dd className="counts__number">{count}</dd>
          </div>
        ))}
      </dl>
      <div className="match">
        <table className="match__table">
          <thead>
            <tr>
              <th>No.</th>
              <th>扱い</th>
              <th>タイトル</th>
              <th>公開</th>
              <th>フォルダ URL</th>
              <th>論文ファイル</th>
            </tr>
          </thead>
          <tbody>
            {intake.rows.map(row => (
              <tr key={row.index}>
                <td>{row.index + 1}</td>
                <td>{row.action === 'new' ? '新規' : `更新（${row.target_id}）`}</td>
                <td>{row.title}</td>
                <td>{row.restricted ? '先生に確認が必要' : '公開してよい'}</td>
                <td>{row.folder_url === '' ? 'なし' : 'あり'}</td>
                <td>
                  {withPaper.has(`R${row.index}`)
                    ? '登録する'
                    : row.has_paper
                      ? '登録済み'
                      : 'なし'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {hasKey ? (
        <Checkbox
          label="公開と同時に、要点の作成と索引の更新まで行う"
          checked={buildAfter}
          onChange={event => setBuildAfter(event.target.checked)}
        />
      ) : (
        <p className="intake__text">
          管理用のキーを入れると、公開と同時に、要点の作成と索引の更新まで行えます。
        </p>
      )}
      <StepButtons
        busy={intake.busy}
        onBack={intake.back}
        nextLabel="公開する"
        onNext={() => intake.publish(hasKey && buildAfter)}
      />
    </section>
  );
}
