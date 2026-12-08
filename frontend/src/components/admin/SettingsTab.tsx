import type {FontSize} from '../../api/adminTypes';
import {Button} from '../ui/Button';

const FONTS: FontSize[] = ['標準', '大', '特大'];

type SettingsTabProps = {
  font: FontSize;
  onFont: (font: FontSize) => void;
};

/** 管理画面の「設定」。 */
export function SettingsTab({font, onFont}: SettingsTabProps) {
  return (
    <section aria-label="文字の大きさ">
      <h2 className="admin__heading">文字の大きさ</h2>
      <div className="dialog__actions" role="group" aria-label="文字の大きさ">
        {FONTS.map(item => (
          <Button key={item} aria-pressed={font === item} onClick={() => onFont(item)}>
            {item}
          </Button>
        ))}
      </div>
    </section>
  );
}
