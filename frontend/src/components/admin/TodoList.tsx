import type {TodoItem, TodoTab} from '../../api/buildTypes';
import {Button} from '../ui/Button';

type TodoListProps = {
  items: TodoItem[] | null;
  /** その作業をする画面を開く。まだ無い画面のときは、ボタンを出さない。 */
  canOpen: (tab: TodoTab) => boolean;
  onOpen: (tab: TodoTab) => void;
};

/** いま必要な作業（F-A10）。 */
export function TodoList({items, canOpen, onOpen}: TodoListProps) {
  if (items === null) return null;
  return (
    <section className="todo" aria-label="やること">
      <h2 className="todo__title">やること</h2>
      {items.length === 0 ? (
        <p className="todo__none">今やることはありません。</p>
      ) : (
        <ul className="todo__list">
          {items.map(item => (
            <li key={item.text} className="todo__item">
              <span>{item.text}</span>
              {canOpen(item.tab) && (
                <Button variant="text" onClick={() => onOpen(item.tab)}>
                  開く
                </Button>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
