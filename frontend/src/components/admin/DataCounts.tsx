import type {Overview} from '../../api/adminDataTypes';

/** 件数（F-A40）。 */
export function DataCounts({overview}: {overview: Overview}) {
  const items = [
    ['検索に出る卒論', overview.searchable],
    ['アブストラクトあり', overview.with_abstract],
    ['要点あり', overview.with_summary],
    ['URL あり', overview.with_url],
    ['承認待ち', overview.pending],
    ['差し戻し', overview.rejected],
  ] as const;
  return (
    <dl className="counts">
      {items.map(([label, count]) => (
        <div key={label} className="counts__item">
          <dt className="counts__label">{label}</dt>
          <dd className="counts__number">{count}</dd>
        </div>
      ))}
    </dl>
  );
}
