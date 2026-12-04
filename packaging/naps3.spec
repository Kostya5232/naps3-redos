%global debug_package %{nil}
%global __os_install_post %{nil}
%global __arch_install_post %{nil}
%global _unitdir /usr/lib/systemd/system
%global _licensedir /usr/share/licenses

Name:           naps3
Version:        0.9.10
Release:        1.red80
Summary:        Сканирование документов через SANE и eSCL
License:        MIT AND BSD-2-Clause
Source0:        %{name}-%{version}.tar.gz

Requires:       python3
Requires:       python3-gobject
Requires:       gtk3
Requires:       python3-pillow
Requires:       sane-backends
Requires:       sane-backends-drivers-scanners
Requires:       sane-airscan
Requires:       ipp-usb
Requires:       poppler-utils
Requires:       libtiff.so.5()(64bit)
Requires:       libjpeg.so.62()(64bit)
Requires:       libusb-1.0.so.0()(64bit)
Requires(post): systemd
Requires(postun): systemd

%description
GTK-приложение для USB- и сетевого сканирования со стекла и автоподатчика,
ручного и аппаратного дуплекса, изменения порядка страниц и сохранения PDF
или изображений. Восстановление остаётся привязано к выбранному МФУ, а файлы
при экспорте защищены временной записью и откатом. Пакет также содержит
исправленный транспорт ipp-usb для HP LaserJet Pro M428/M429.

%prep
%setup -q

%build

%install
rm -rf %{buildroot}

install -Dpm0755 naps3.py \
    %{buildroot}%{_libexecdir}/naps3/naps3.py
install -Dpm0644 windows_backend.py \
    %{buildroot}%{_libexecdir}/naps3/windows_backend.py
install -Dpm0644 kyocera_driver.py \
    %{buildroot}%{_libexecdir}/naps3/kyocera_driver.py
install -Dpm0755 ipp-usb-naps3 \
    %{buildroot}%{_libexecdir}/naps3/ipp-usb-naps3
install -Dpm0644 ipp-usb.conf \
    %{buildroot}%{_libexecdir}/naps3/ipp-usb-conf/ipp-usb.conf
install -Dpm0644 ipp-usb-m428.conf \
    %{buildroot}%{_libexecdir}/naps3/ipp-usb-quirks/90-naps3-hp-m428.conf

install -Dpm0755 packaging/naps3-launcher \
    %{buildroot}%{_bindir}/naps3
install -Dpm0644 packaging/ru.redos.NAPS3.desktop \
    %{buildroot}%{_datadir}/applications/ru.redos.NAPS3.desktop
install -Dpm0644 naps3.svg \
    %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/naps3.svg
install -Dpm0644 naps3.png \
    %{buildroot}%{_datadir}/icons/hicolor/256x256/apps/naps3.png
install -Dpm0755 packaging/naps3-usb-permissions \
    %{buildroot}%{_libexecdir}/naps3/naps3-usb-permissions
install -Dpm0644 packaging/99-naps3-canon-mf4410.rules \
    %{buildroot}%{_prefix}/lib/udev/rules.d/99-naps3-canon-mf4410.rules
install -Dpm0644 packaging/99-naps3-kyocera-ma4000x.rules \
    %{buildroot}%{_prefix}/lib/udev/rules.d/99-naps3-kyocera-ma4000x.rules

install -Dpm0644 packaging/ipp-usb-naps3-rpm.service.conf \
    %{buildroot}%{_sysconfdir}/systemd/system/ipp-usb.service.d/90-naps3-m428.conf
install -Dpm0644 README.txt \
    %{buildroot}%{_docdir}/%{name}/README.txt
install -Dpm0644 RPM_INSTALL.txt \
    %{buildroot}%{_docdir}/%{name}/RPM_INSTALL.txt
install -Dpm0644 LICENSE \
    %{buildroot}%{_licensedir}/%{name}/LICENSE
install -Dpm0644 LICENSE.ipp-usb \
    %{buildroot}%{_licensedir}/%{name}/LICENSE.ipp-usb

%check
/usr/bin/python3 -m py_compile naps3.py windows_backend.py kyocera_driver.py
/usr/bin/bash -n packaging/naps3-launcher
/usr/bin/bash -n packaging/naps3-usb-permissions

%post
/usr/bin/systemctl daemon-reload >/dev/null 2>&1 || :
/usr/bin/systemctl restart ipp-usb.service >/dev/null 2>&1 || :
/usr/bin/rm -f /etc/udev/rules.d/60-naps3-scanners.rules \
    /etc/udev/rules.d/99-naps3-canon-mf4410.rules \
    /etc/udev/rules.d/99-naps3-kyocera-ma4000x.rules >/dev/null 2>&1 || :
%{_libexecdir}/naps3/naps3-usb-permissions >/dev/null 2>&1 || :
/usr/bin/update-desktop-database %{_datadir}/applications >/dev/null 2>&1 || :
/usr/bin/gtk-update-icon-cache -f %{_datadir}/icons/hicolor >/dev/null 2>&1 || :
exit 0

%postun
/usr/bin/systemctl daemon-reload >/dev/null 2>&1 || :
/usr/bin/udevadm control --reload-rules >/dev/null 2>&1 || :
if [ "$1" -eq 0 ]; then
    /usr/bin/systemctl restart ipp-usb.service >/dev/null 2>&1 || :
    /usr/bin/udevadm trigger --action=add --subsystem-match=usb \
        --attr-match=idVendor=04a9 --attr-match=idProduct=2737 >/dev/null 2>&1 || :
    /usr/bin/udevadm trigger --action=add --subsystem-match=usb \
        --attr-match=idVendor=0482 --attr-match=idProduct=0de0 >/dev/null 2>&1 || :
fi
/usr/bin/update-desktop-database %{_datadir}/applications >/dev/null 2>&1 || :
/usr/bin/gtk-update-icon-cache -f %{_datadir}/icons/hicolor >/dev/null 2>&1 || :
exit 0

%files
%{_bindir}/naps3
%dir %{_libexecdir}/naps3
%{_libexecdir}/naps3/naps3.py
%{_libexecdir}/naps3/windows_backend.py
%{_libexecdir}/naps3/kyocera_driver.py
%{_libexecdir}/naps3/ipp-usb-naps3
%{_libexecdir}/naps3/naps3-usb-permissions
%dir %{_libexecdir}/naps3/ipp-usb-conf
%{_libexecdir}/naps3/ipp-usb-conf/ipp-usb.conf
%dir %{_libexecdir}/naps3/ipp-usb-quirks
%{_libexecdir}/naps3/ipp-usb-quirks/90-naps3-hp-m428.conf
%{_datadir}/applications/ru.redos.NAPS3.desktop
%{_datadir}/icons/hicolor/scalable/apps/naps3.svg
%{_datadir}/icons/hicolor/256x256/apps/naps3.png
%{_prefix}/lib/udev/rules.d/99-naps3-canon-mf4410.rules
%{_prefix}/lib/udev/rules.d/99-naps3-kyocera-ma4000x.rules
%{_sysconfdir}/systemd/system/ipp-usb.service.d/90-naps3-m428.conf
%doc %{_docdir}/%{name}/README.txt
%doc %{_docdir}/%{name}/RPM_INSTALL.txt
%license %{_licensedir}/%{name}/LICENSE
%license %{_licensedir}/%{name}/LICENSE.ipp-usb

%changelog
* Fri Dec 04 2026 NAPS3 contributors <noreply@localhost> - 0.9.10-1.red80
- Offer all discovered local USB scanners in one chooser.
- Keep SANE discovery active when ipp-usb reports a scanner.
- Correct the Windows TWAIN connection status.

* Wed Nov 18 2026 NAPS3 contributors <noreply@localhost> - 0.9.9-1.red80
- Keep private USB MA4000x discovery available alongside another eSCL scanner
- Extend MA4000x connection timeouts and retry a transient busy open once
- Check vendor library loading and exact USB node access before discovery
- Require the actual libtiff, libjpeg and libusb ABIs used by the vendor backend

* Thu Nov 05 2026 NAPS3 contributors <noreply@localhost> - 0.9.8-1.red80
- Follow a selected network scanner by its exact DNS-SD service after IP changes
- Bound retries for a sleeping Kyocera MA4000x USB feeder reporting no documents
- Use the correct default port for HTTPS eSCL

* Wed Oct 07 2026 NAPS3 contributors <noreply@localhost> - 0.9.7-1.red80

- Offer an official, checksum-pinned Kyocera MA4000x SANE driver on USB connect
- Install only required vendor files in the user's profile without RPM scripts
- Grant USB access only to the exact Kyocera 0482:0de0 device

* Fri Sep 25 2026 NAPS3 contributors <noreply@localhost> - 0.9.5-1.red80
- Add an isolated Windows TWAIN backend for scanners with failing WIA drivers
- Verify Kyocera ECOSYS MA4000x USB flatbed and feeder scans
- Keep Linux scanning behavior and existing WIA profiles unchanged

* Fri Sep 25 2026 NAPS3 contributors <noreply@localhost> - 0.9.4-1.red80
- Pin tested Cairo version in Windows package to fix early GUI startup crash
- Check that the packaged Windows application opens its visible window
- Keep Linux scanning behavior unchanged

* Fri Sep 25 2026 NAPS3 contributors <noreply@localhost> - 0.9.3-1.red80
- Correct WIA flatbed and feeder item selection on Windows
- Prevent a search filter from scanning a different saved device
- Retry transient WIA general errors only on the selected scanner

* Fri Sep 11 2026 NAPS3 contributors <noreply@localhost> - 0.9.2-1.red80
- Replace the Windows PowerShell WIA bridge with a native helper
- Keep the Windows GUI available when optional scanner components are blocked
- Record early Windows startup failures in startup.log

* Fri Sep 11 2026 NAPS3 contributors <noreply@localhost> - 0.9.1-1.red80
- Добавлен автоматический DNS-SD/mDNS-поиск сетевых eSCL-сканеров в Windows.
- Диалог подключения сообщает результат поиска и сохраняет ручной ввод адреса.

* Thu Sep 10 2026 NAPS3 contributors <noreply@localhost> - 0.9.0-1.red80
- Добавлен официальный CLI регистрации выбранного сканера для Printer Doctor.
- Профиль проверяется по точному SANE ID или eSCL-адресу без общего поиска.
- Настройки обновляются атомарно с резервной копией и блокировкой открытого GUI.
- Запись пользовательского профиля от root запрещена.

* Thu Sep 10 2026 NAPS3 contributors <noreply@localhost> - 0.8.4-1.red80
- Устранена гонка фоновой проверки профиля с запуском SANE-сканирования.
- Повторный поиск блокирует начало сканирования до завершения.
- Device busy один раз повторяется на том же выбранном USB-устройстве.

* Thu Sep 10 2026 NAPS3 contributors <noreply@localhost> - 0.8.3-1.red80
- Повреждённые ответы SANE отбрасываются до передачи страницы в GTK.
- Устранено повторное открытие окон ошибки предпросмотра.
- Ограничены очередь сообщений backend, пакет страниц и параллельная обработка.
- Диагностика USB-прав и отсутствующего backend обобщена для разных сканеров.

* Wed Sep 09 2026 NAPS3 contributors <noreply@localhost> - 0.8.2-1.red80
- Исправлены права USB Canon MF4410 в удалённых графических сессиях.
- Правило применяется после системных SANE-правил и к подключённому устройству.

* Wed Sep 09 2026 NAPS3 contributors <noreply@localhost> - 0.8.1-1.red80
- Удалены автоматический фильтр MFP-YUR и приоритет HP при выборе устройства.
- Добавлен поиск локальных SANE-сканеров, включая Canon pixma.
- Добавлено правило доступа udev для Canon MF4410 (04a9:2737).

* Tue Sep 08 2026 NAPS3 contributors <noreply@localhost> - 0.8-1.red80
- Добавлена отдельная сборка для Windows с системным backend WIA.
- Linux backend SANE/eSCL и существующий интерфейс сохранены.
- Импорт PDF использует встроенный pdftoppm в Windows-пакете.

* Tue Sep 08 2026 NAPS3 contributors <noreply@localhost> - 0.7-1.red80
- Восстановление соединения больше не переключает задание на другое МФУ.
- Изменения страниц блокируются во время сохранения.
- Результат записывается во временные файлы с проверкой и откатом замены.
- При закрытии предлагается сохранить несохранённый документ.

* Thu Jul 30 2026 NAPS3 contributors <noreply@localhost> - 0.6.7-1.red80
- В список форматов отдельных файлов добавлен PDF.
- Каждая страница сохраняется отдельным одностраничным PDF.
- PDF выбран форматом по умолчанию.

* Thu Jul 30 2026 NAPS3 contributors <noreply@localhost> - 0.6.6-2.red80
- Защищено обновление RPM от смешивания со старыми ручными скриптами.
- Восстанавливающее обновление для повреждённой ручным удалением установки.

* Thu Jul 30 2026 NAPS3 contributors <noreply@localhost> - 0.6.6-1.red80
- Отмена сканирования больше не оставляет зависший backend и занятый UI.
- Выделение страницы сохраняется после поворота и перестроения эскизов.

* Thu Jul 30 2026 NAPS3 contributors <noreply@localhost> - 0.6.5-1.red80
- Первый переносимый пакет для РЕД ОС 8 x86_64.
- Исправлен ZLP/backoff USB-транспорта HP M428/M429.
- Сохранено надёжное пакетное получение всех страниц АПД.
