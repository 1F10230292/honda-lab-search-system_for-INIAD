import {FIGURE_SIZES, type FigureSize} from '../hooks/useFigureSize';
import {Button} from './ui/Button';

type FigureSizePickerProps = {
  size: FigureSize;
  onChoose: (size: FigureSize) => void;
};

/** 会話だけのときの画像の大きさを、その場で切り替えて比べる（大きさを決めるまでの仮の部品）。 */
export function FigureSizePicker({size, onChoose}: FigureSizePickerProps) {
  return (
    <div className="paper-chat__sizes" role="group" aria-label="画像の大きさ">
      <span className="paper-chat__places-label">画像の大きさ</span>
      {FIGURE_SIZES.map(item => (
        <Button key={item} aria-pressed={size === item} onClick={() => onChoose(item)}>
          {item}
        </Button>
      ))}
    </div>
  );
}
