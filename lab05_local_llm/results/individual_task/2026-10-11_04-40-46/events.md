# Индивидуальное задание. Классификация событий ИБ

**Модель:** `google/gemma-3-4b`


## Событие 1

**Вход:** Пять неуспешных входов, затем успешный вход с нового IP.

**Время:** 27.712 с | **JSON извлечён:** да

**Результат:**

```json
{
  "risk_level": "high",
  "category": "Brute Force Attack",
  "reason": "Multiple failed login attempts followed by a successful login from an unexpected IP address strongly suggests a brute-force attack or credential stuffing attempt.",
  "recommended_action": "Immediately investigate the source IP address, review user account activity, implement multi-factor authentication (MFA), and consider rate limiting login attempts.",
  "_elapsed_s": 27.712
}
```


## Событие 2

**Вход:** Пользователь скачал 2 ГБ данных в нерабочее время.

**Время:** 7.06 с | **JSON извлечён:** да

**Результат:**

```json
{
  "risk_level": "low",
  "category": "Data Exfiltration",
  "reason": "Неопределенное скачивание большого объема данных в нерабочее время может указывать на потенциальную утечку данных, но без дополнительного контекста (например, тип данных, источник) риск остается низким.",
  "recommended_action": "Мониторинг активности пользователя. Проверка источника скачанных данных. Уточнение цели скачивания у пользователя.",
  "_elapsed_s": 7.06
}
```


## Событие 3

**Вход:** Обычный вход сотрудника в 9:00 с рабочего ноутбука.

**Время:** 4.393 с | **JSON извлечён:** да

**Результат:**

```json
{
  "risk_level": "low",
  "category": "User Behavior",
  "reason": "Normal user activity during working hours. No unusual patterns or indicators of compromise.",
  "recommended_action": "Monitor for deviations from established baseline behavior.",
  "_elapsed_s": 4.393
}
```


## Событие 4

**Вход:** Обнаружено подключение к известному C2-домену.

**Время:** 7.618 с | **JSON извлечён:** да

**Результат:**

```json
{
  "risk_level": "high",
  "category": "Command and Control",
  "reason": "Подключение к известному C2-домену указывает на потенциальную компрометацию системы и использование ее для злонамеренных целей.",
  "recommended_action": "Немедленно изолировать зараженную систему от сети. Провести расследование для определения масштаба компрометации, выявить используемые инструменты и методы атак. Заблокировать домен на уровне сетевого экрана и DNS.",
  "_elapsed_s": 7.618
}
```
