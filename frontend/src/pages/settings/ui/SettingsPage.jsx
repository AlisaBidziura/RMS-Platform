import { ResetPanel } from './ResetPanel.jsx'
import { PageHeading } from '../../../shared/ui/index.js'

export function SettingsPage({ role, userName }) {
  return <>
    <PageHeading eyebrow="УЧЁТНАЯ ЗАПИСЬ" title="Настройки" />
    <section className="panel settings-panel">
      <h2>Текущий пользователь</h2>
      <div className="about-row"><span>Логин</span><b>{userName}</b></div>
      <div className="about-row"><span>Роль</span><b>{role}</b></div>
      <div className="about-row"><span>Авторизация</span><b>JWT</b></div>
    </section>
    {role === 'Администратор' && <ResetPanel />}
  </>
}
