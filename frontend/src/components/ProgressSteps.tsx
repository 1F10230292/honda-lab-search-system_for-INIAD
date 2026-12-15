import {Check} from 'lucide-react';

type ProgressStepsProps = {
  /** サーバーから届いた進み具合。古い順。最後の 1 つが、いましていること。 */
  steps: string[];
};

/** 答えを待っている間、AI がいま何をしているかを、段階の一覧で見せる。答えが届いたら消える。 */
export function ProgressSteps({steps}: ProgressStepsProps) {
  if (steps.length === 0) return null;
  const last = steps.length - 1;
  return (
    <ol className="progress" role="status">
      {steps.map((step, index) => (
        <li key={index} className={index === last ? 'progress__step progress__step--now' : 'progress__step'}>
          {index === last ? <span className="progress__dot" aria-hidden /> : <Check size={14} aria-hidden />}
          <span>{index === last ? `${step}…` : step}</span>
        </li>
      ))}
    </ol>
  );
}
