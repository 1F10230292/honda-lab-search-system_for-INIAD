import * as DropdownMenu from '@radix-ui/react-dropdown-menu';
import type {ReactNode} from 'react';

export type MenuItem = {
  label: string;
  icon: ReactNode;
  onSelect: () => void;
  /** この項目の上に、区切りの線を入れる。 */
  separated?: boolean;
};

type MenuProps = {
  /** メニューを開くボタン（Button を渡す）。 */
  trigger: ReactNode;
  /** メニューのいちばん上に出す、小さな説明。 */
  note?: string;
  items: MenuItem[];
};

/**
 * ボタンから開くメニュー。開閉・キーボードでの操作・外側を押すと閉じる動きは、Radix UI に任せる。
 * 見た目は、ほかの部品と同じ決まり（白地に枠線、影なし）で、ここの CSS が付ける。
 */
export function Menu({trigger, note, items}: MenuProps) {
  return (
    <DropdownMenu.Root>
      <DropdownMenu.Trigger asChild>{trigger}</DropdownMenu.Trigger>
      <DropdownMenu.Portal>
        <DropdownMenu.Content className="menu" align="end" sideOffset={4}>
          {note !== undefined && <DropdownMenu.Label className="menu__note">{note}</DropdownMenu.Label>}
          {items.map(item => (
            <div key={item.label}>
              {item.separated === true && <DropdownMenu.Separator className="menu__line" />}
              <DropdownMenu.Item className="menu__item" onSelect={item.onSelect}>
                {item.icon}
                {item.label}
              </DropdownMenu.Item>
            </div>
          ))}
        </DropdownMenu.Content>
      </DropdownMenu.Portal>
    </DropdownMenu.Root>
  );
}
