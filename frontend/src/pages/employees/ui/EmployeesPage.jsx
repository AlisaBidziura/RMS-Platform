import { PageHeading } from '../../../shared/ui/index.js'

export function EmployeesPage({ role, userName }) {
  return <>
    <PageHeading eyebrow="УЧЁТНАЯ ЗАПИСЬ" title="Сотрудники и роли" />
    <section className="panel settings-panel">
      <h2>Текущий пользователь</h2>
      <div className="about-row"><span>Логин</span><b>{userName}</b></div>
      <div className="about-row"><span>Роль</span><b>{role}</b></div>
      <p>Список других сотрудников недоступен в текущей версии API.</p>
    </section>
  </>
}
