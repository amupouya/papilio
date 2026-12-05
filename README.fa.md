<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.png">
    <img src="assets/logo-light.png" width="600" alt="نشان Papilio">
  </picture>
  <h1>Papilio</h1>
  <p>ابزارهای قابل‌استفادهٔ مجدد برای سرویس‌ها، workerها و برنامه‌های پایتون</p>
  <p><a href="CHANGELOG.md">6.0.0.dev1</a> · Python 3.13+ · <a href="LICENSE">MIT</a> · <a href="README.md">English</a></p>
</div>

Papilio کارهایی را که در پروژه‌های پایتون تکرار می‌شوند یک‌جا جمع می‌کند، از
تراکنش دیتابیس و پیش‌فرض‌های روتر تا اعتبارسنجی ورودی و discovery. هر قابلیت
مستقیم قابل استفاده خواهد بود. برای منابعی که چرخهٔ عمر دارند، برنامه می‌تواند
همان منبع را از طریق provider اختیاری Dishka تزریق کند.

## نصب نسخهٔ توسعه

نسخهٔ `6.0.0.dev1` بستهٔ پایه و مسیر import به نام `papilio.db` را دارد.
APIهای دیتابیس و وب در دست طراحی‌اند. از ریشهٔ مخزن، در یک محیط مجازی با
پایتون ۳.۱۳ یا جدیدتر، این دستورها را اجرا کنید.

```sh
python -m pip install .
python -I -c "from importlib.metadata import version; import papilio.db; print(version('papilio'))"
```

خروجی فرمان `6.0.0.dev1` است.

[راهنمای نصب](docs/README.md) · [راهنمای مشارکت](CONTRIBUTING.md)
