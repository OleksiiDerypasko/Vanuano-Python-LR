# Встановка та налаштування
**Залежності**: запустіть скрипт встановлення залежностей:

`python install_deps.py`

**Java (для PySpark)**

1. **Завантаження:** перейдіть за посиланням і завантажте JDK 17 (Windows MSI):

	`https://download.oracle.com/java/17/archive/jdk-17.0.12_windows-x64_bin.msi`

2. **Встановлення:** запустіть завантажений `.msi` і виконайте інсталяцію за замовчуванням.

3. **Додавання змінних оточення:**

	- Відкрийте: `Win + R` → введіть `sysdm.cpl` → вкладка **Advanced** → **Environment Variables…**
	- У секції **System variables** натисніть **New...** і додайте:
	  - Name: `JAVA_HOME`
	  - Value: `C:\Program Files\Java\jdk-17`
	- Знайдіть змінну `Path` у **System variables**, оберіть **Edit**, додайте новий рядок:
	  - `%JAVA_HOME%\bin`

4. **Перевірка:** відкрийте командний рядок (`Win + R` → `cmd`) і виконайте:

	`java -version`

	Очікуваний приклад виводу: `java version "17.0.12" 2024-07-16 LTS` або схожий.



