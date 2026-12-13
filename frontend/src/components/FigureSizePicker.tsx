import {FIGURE_SIZE_MAX, FIGURE_SIZE_MIN, FIGURE_SIZE_STEP} from '../hooks/useFigureSize';

type FigureSizePickerProps = {
  size: number;
  onChoose: (size: number) => void;
};

/** 会話だけのときの画像の大きさを、スライダーで動かして比べる（大きさを決めるまでの仮の部品）。 */
export function FigureSizePicker({size, onChoose}: FigureSizePickerProps) {
  return (
    <label className="paper-chat__sizes">
      <span className="paper-chat__places-label">画像の大きさ</span>
      <input
        type="range"
        className="paper-chat__size-slider"
        min={FIGURE_SIZE_MIN}
        max={FIGURE_SIZE_MAX}
        step={FIGURE_SIZE_STEP}
        value={size}
        onChange={event => onChoose(Number(event.target.value))}
      />
      <output className="paper-chat__size-value">{size}px</output>
    </label>
  );
}
