import {useState} from 'react';
import {fetchModels, saveModel, testModel, type SettingsView} from '../../api/settingsTypes';
import {messageOf} from '../../hooks/useAdminData';
import {Button} from '../ui/Button';
import {TextInput} from '../ui/TextInput';

type ModelSectionProps = {
  view: SettingsView;
  apiKey: string;
  onAskKey: () => void;
  onSaved: () => Promise<void>;
};

/** 回答に使うモデルの切り替え（F-A70）。 */
export function ModelSection({view, apiKey, onAskKey, onSaved}: ModelSectionProps) {
  const [name, setName] = useState(view.model);
  const [models, setModels] = useState<string[]>([]);
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);

  const run = async (work: () => Promise<string>) => {
    setBusy(true);
    setNote('');
    try {
      setNote(await work());
    } catch (reason) {
      setNote(messageOf(reason));
    } finally {
      setBusy(false);
    }
  };
  const load = () =>
    run(async () => {
      const found = await fetchModels(apiKey);
      setModels(found);
      return `${found.length} 件のモデルが使えます。入力欄で選べます。`;
    });
  const test = () => run(async () => (await testModel(name.trim(), apiKey)).text);
  const save = (model: string) =>
    run(async () => {
      await saveModel(model);
      await onSaved();
      setName(model === '' ? view.default_model : model);
      return model === '' ? '既定のモデルに戻しました。' : `${model} に切り替えました。`;
    });
  const needsKey = apiKey === '';
  return (
    <section aria-label="モデル">
      <h2 className="admin__heading">回答に使うモデル</h2>
      <p className="intake__text">
        いまのモデル：{view.model}
        {view.model === view.default_model ? '（既定）' : `（既定は ${view.default_model}）`}
      </p>
      {needsKey && (
        <p className="admin__alert">
          一覧と接続テストには、管理用の API キーが要ります。
          <Button variant="text" onClick={onAskKey}>
            キーを入れる
          </Button>
        </p>
      )}
      <div className="settings__row">
        <TextInput
          label="モデルの名前"
          value={name}
          maxLength={100}
          list="settings-models"
          onChange={event => setName(event.target.value)}
        />
        <datalist id="settings-models">
          {models.map(model => (
            <option key={model} value={model} />
          ))}
        </datalist>
        <Button disabled={busy || needsKey} onClick={() => void load()}>
          一覧を読み込む
        </Button>
        <Button disabled={busy || needsKey || name.trim() === ''} onClick={() => void test()}>
          接続テスト
        </Button>
        <Button
          variant="primary"
          disabled={busy || name.trim() === '' || name.trim() === view.model}
          onClick={() => void save(name.trim())}
        >
          切り替える
        </Button>
      </div>
      <Button
        variant="text"
        disabled={busy || view.model === view.default_model}
        onClick={() => void save('')}
      >
        既定に戻す
      </Button>
      {note !== '' && (
        <p className="intake__text" role="status">
          {note}
        </p>
      )}
    </section>
  );
}
