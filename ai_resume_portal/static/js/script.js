document.addEventListener('DOMContentLoaded', function() {
    const root = document.documentElement;
    applyAppearance(root.dataset.theme, root.dataset.customColor);

    const appearanceForm = document.querySelector('[data-appearance-form]');
    if (appearanceForm) {
        initializeAppearancePreview(appearanceForm);
    }

    const closeBtns = document.querySelectorAll('.close-btn');
    closeBtns.forEach(btn => btn.addEventListener('click', function() {
        this.closest('.alert')?.remove();
    }));

    setTimeout(() => {
        const alerts = document.querySelectorAll('.alert');
        alerts.forEach(alert => alert.remove());
    }, 5000);

    const searchInput = document.querySelector('.search-bar input');
    if (searchInput) {
        searchInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                const searchTerm = this.value;
                if (searchTerm.trim()) {
                    window.location.href = `/jobs/?query=${encodeURIComponent(searchTerm.trim())}`;
                }
            }
        });
    }

    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            const requiredFields = form.querySelectorAll('[required]');
            let isValid = true;
            requiredFields.forEach(field => {
                if (!field.value.trim()) {
                    isValid = false;
                    field.style.borderColor = 'var(--danger)';
                } else {
                    field.style.borderColor = 'var(--gray-light)';
                }
            });
            if (!isValid) {
                e.preventDefault();
                showNotification('Please fill in all required fields', 'error');
            }
        });
    });

    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });

    const fileInputs = document.querySelectorAll('input[type="file"]');
    fileInputs.forEach(input => {
        input.addEventListener('change', function() {
            const fileName = this.files[0]?.name;
            if (fileName) {
                const label = document.createElement('p');
                label.textContent = `Selected: ${fileName}`;
                label.style.marginTop = '10px';
                label.style.color = '#9d9eff';
                label.style.fontWeight = '700';
                const existingLabel = this.parentElement.querySelector('p');
                if (existingLabel) {
                    existingLabel.remove();
                }
                this.parentElement.appendChild(label);
            }
        });
    });

    const menuToggle = document.querySelector('.menu-toggle');
    const overlay = document.querySelector('.sidebar-overlay');
    const sidebar = document.querySelector('.sidebar');
    menuToggle?.addEventListener('click', function() {
        if (sidebar) {
            const isOpen = sidebar.classList.toggle('active');
            overlay?.classList.toggle('active', isOpen);
            menuToggle.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
            menuToggle.innerHTML = isOpen ? '<i class="fas fa-times"></i>' : '<i class="fas fa-bars"></i>';
        }
    });
    overlay?.addEventListener('click', function() {
        sidebar?.classList.remove('active');
        overlay.classList.remove('active');
        menuToggle.setAttribute('aria-expanded', 'false');
        menuToggle.innerHTML = '<i class="fas fa-bars"></i>';
    });
});

const APPEARANCE_THEMES = new Set([
    'emerald-luxury',
    'arctic-teal',
    'champagne-gold',
    'crimson-titanium',
    'midnight-blue',
    'titanium-silver',
    'pure-light',
    'custom'
]);
const HEX_COLOR_PATTERN = /^#[0-9a-fA-F]{6}$/;

function applyAppearance(theme, customColor) {
    const root = document.documentElement;
    const selectedTheme = APPEARANCE_THEMES.has(theme) ? theme : 'midnight-blue';
    root.dataset.theme = selectedTheme;
    const themeColorMeta = document.querySelector('meta[name="theme-color"]');
    if (themeColorMeta) {
        themeColorMeta.content = selectedTheme === 'pure-light' ? '#f4f6fb' : '#07091a';
    }
    root.style.removeProperty('--color-brand');
    root.style.removeProperty('--color-brand-strong');
    root.style.removeProperty('--color-brand-bright');
    root.style.removeProperty('--color-brand-contrast');
    root.style.removeProperty('--color-accent');
    root.style.removeProperty('--color-glow-primary');
    root.style.removeProperty('--color-glow-accent');
    root.style.removeProperty('--gradient-1');
    root.style.removeProperty('--gradient-2');

    if (selectedTheme !== 'custom' || !HEX_COLOR_PATTERN.test(customColor || '')) {
        return;
    }

    root.style.setProperty('--color-brand', customColor);
    root.style.setProperty('--color-brand-strong', `color-mix(in srgb, ${customColor} 72%, #10172a)`);
    root.style.setProperty('--color-brand-bright', `color-mix(in srgb, ${customColor} 72%, white)`);
    root.style.setProperty('--color-accent', customColor);
    root.style.setProperty('--color-glow-primary', `color-mix(in srgb, ${customColor} 14%, transparent)`);
    root.style.setProperty('--color-glow-accent', `color-mix(in srgb, ${customColor} 8%, transparent)`);
    root.style.setProperty('--gradient-1', `linear-gradient(135deg, ${customColor}, color-mix(in srgb, ${customColor} 72%, #10172a))`);
    root.style.setProperty('--gradient-2', `linear-gradient(135deg, color-mix(in srgb, ${customColor} 72%, white), ${customColor})`);
    root.style.setProperty('--color-brand-contrast', contrastingTextColor(customColor));
}

function contrastingTextColor(hexColor) {
    const channels = hexColor.slice(1).match(/.{2}/g).map(channel => parseInt(channel, 16) / 255);
    const luminance = channels
        .map(channel => channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4)
        .reduce((sum, channel, index) => sum + channel * [0.2126, 0.7152, 0.0722][index], 0);
    const whiteContrast = 1.05 / (luminance + 0.05);
    const darkContrast = (luminance + 0.05) / 0.05;
    return whiteContrast >= darkContrast ? '#FFFFFF' : '#10172A';
}

function initializeAppearancePreview(container) {
    const hexInput = container.querySelector('[data-theme-hex]');
    const colorPicker = container.querySelector('#appearance-color-picker');
    const cancelButton = container.querySelector('#appearance-cancel');
    const selectedLabel = container.querySelector('#selected-theme-label');
    const customPreview = container.querySelector('#custom-color-preview');
    const savedTheme = container.dataset.savedTheme || 'midnight-blue';
    const savedColor = container.dataset.savedColor || '';
    const radios = [...container.querySelectorAll('input[name="theme"]')];

    const selectedTheme = () => radios.find(radio => radio.checked)?.value || 'midnight-blue';
    const refresh = (usePickerFallback = false) => {
        const theme = selectedTheme();
        let color = hexInput.value.trim();
        if (theme === 'custom' && !HEX_COLOR_PATTERN.test(color)) {
            if (!usePickerFallback) {
                return;
            }
            color = colorPicker.value;
            hexInput.value = color.toUpperCase();
        }
        applyAppearance(theme, color);
        const selectedRadio = radios.find(radio => radio.checked);
        if (selectedLabel) {
            selectedLabel.textContent = selectedRadio?.closest('[data-theme-option]')?.querySelector('.appearance-theme-name')?.textContent || '';
        }
        if (customPreview && HEX_COLOR_PATTERN.test(color)) {
            customPreview.style.backgroundColor = color;
        }
    };

    radios.forEach(radio => radio.addEventListener('change', () => refresh(radio.value === 'custom')));
    hexInput.addEventListener('input', () => {
        const color = hexInput.value.trim();
        if (HEX_COLOR_PATTERN.test(color)) {
            colorPicker.value = color;
            const customRadio = radios.find(radio => radio.value === 'custom');
            if (customRadio) {
                customRadio.checked = true;
            }
        }
        refresh();
    });
    colorPicker.addEventListener('input', () => {
        hexInput.value = colorPicker.value.toUpperCase();
        const customRadio = radios.find(radio => radio.value === 'custom');
        if (customRadio) {
            customRadio.checked = true;
        }
        refresh();
    });
    cancelButton.addEventListener('click', () => {
        const savedRadio = radios.find(radio => radio.value === savedTheme);
        radios.forEach(radio => { radio.checked = radio === savedRadio; });
        hexInput.value = savedColor;
        colorPicker.value = HEX_COLOR_PATTERN.test(savedColor) ? savedColor : '#7475FF';
        refresh();
    });
    refresh(true);
}

function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `alert alert-${type}`;
    notification.innerHTML = `
        ${message}
        <span class="close-btn">&times;</span>
    `;
    
    const messagesContainer = document.querySelector('.messages') || createMessagesContainer();
    messagesContainer.appendChild(notification);
    
    notification.querySelector('.close-btn').addEventListener('click', function() {
        notification.remove();
    });
    
    setTimeout(() => notification.remove(), 5000);
}

function createMessagesContainer() {
    const container = document.createElement('div');
    container.className = 'messages';
    const contentArea = document.querySelector('.content-area');
    contentArea.insertBefore(container, contentArea.firstChild);
    return container;
}
