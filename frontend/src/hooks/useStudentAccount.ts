import {useEffect, useState} from 'react';
import {fetchStudentMe, logInStudent, logOutStudent, signUp} from '../api/accountApi';
import type {StudentAccountRequest, StudentMe} from '../api/accountTypes';

const messageOf = (error: unknown) => (error instanceof Error ? error.message : '');

/** 学生のログインの状態。me が null の間は、まだ分かっていない。 */
export function useStudentAccount() {
  const [me, setMe] = useState<StudentMe | null>(null);
  const [error, setError] = useState('');

  const reload = () =>
    fetchStudentMe().then(
      next => {
        setMe(next);
        setError('');
      },
      (reason: unknown) => setError(messageOf(reason)),
    );
  useEffect(() => {
    void reload();
  }, []);

  const enter = (mode: 'login' | 'signup', account: StudentAccountRequest) => {
    const work = mode === 'signup' ? signUp(account) : logInStudent(account);
    work.then(reload, (reason: unknown) => setError(messageOf(reason)));
  };
  const leave = () => {
    void logOutStudent().then(reload, reload);
  };
  return {me, error, enter, leave};
}
