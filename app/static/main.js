document.addEventListener('DOMContentLoaded', () => {
    const tasksContainer = document.getElementById('tasks-container');
    const addTaskBtn = document.getElementById('add-task-btn');
    const startSessionBtn = document.getElementById('start-session-btn');
    const progressPercentage = document.getElementById('progress-percentage');
    const tasksCount = document.getElementById('tasks-count');
    const circularProgress = document.getElementById('circular-progress');
    const currentDateEl = document.getElementById('current-date');

    // Set current date
    const options = { year: 'numeric', month: 'long', day: 'numeric' };
    currentDateEl.textContent = new Date().toLocaleDateString('en-US', options);

    async function fetchTasks() {
        const res = await fetch('/api/tasks');
        const tasks = await res.json();
        renderTasks(tasks);
        updateProgress(tasks);
    }

    function renderTasks(tasks) {
        tasksContainer.innerHTML = '';
        tasks.forEach(task => {
            const taskEl = document.createElement('div');
            taskEl.className = `flex items-center gap-4 p-4 rounded-xl hover:bg-slate-50 dark:hover:bg-slate-800/50 group transition-all ${task.completed ? 'opacity-60' : ''}`;

            const priorityBadge = task.priority ? `<span class="px-2 py-1 rounded bg-orange-100 dark:bg-orange-900/30 text-orange-600 dark:text-orange-400 text-[10px] font-bold uppercase tracking-wider">${task.priority}</span>` : '';
            const checkIcon = task.completed ? '<span class="material-symbols-outlined text-emerald-500">check_circle</span>' : '';

            taskEl.innerHTML = `
                <input class="w-6 h-6 rounded border-slate-300 dark:border-slate-700 text-primary focus:ring-primary/20 bg-transparent transition-all cursor-pointer" type="checkbox" ${task.completed ? 'checked' : ''}/>
                <div class="flex-1">
                    <h4 class="task-title font-semibold text-slate-800 dark:text-slate-100 ${task.completed ? 'line-through' : ''}"></h4>
                    <p class="text-sm text-slate-500">${task.duration}${task.intensity ? ' • Focus Intensity: ' + task.intensity : ''}</p>
                </div>
                ${priorityBadge}
                ${checkIcon}
            `;

            taskEl.querySelector('.task-title').textContent = task.title;

            const checkbox = taskEl.querySelector('input[type="checkbox"]');
            checkbox.addEventListener('change', () => toggleTask(task.id));

            tasksContainer.appendChild(taskEl);
        });
    }

    async function toggleTask(id) {
        const res = await fetch(`/api/tasks/${id}`, { method: 'PATCH' });
        if (res.ok) {
            fetchTasks();
        }
    }

    async function addTask() {
        const title = prompt('Enter task title:');
        if (!title) return;

        const res = await fetch('/api/tasks', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title, duration: '30 mins', intensity: 'Medium' })
        });

        if (res.ok) {
            fetchTasks();
        }
    }

    function updateProgress(tasks) {
        const total = tasks.length;
        const completed = tasks.filter(t => t.completed).length;
        const percentage = total > 0 ? Math.round((completed / total) * 100) : 0;

        progressPercentage.textContent = `${percentage}%`;
        tasksCount.textContent = `${completed}/${total}`;
        circularProgress.style.setProperty('--progress', `${percentage}%`);
    }

    addTaskBtn.addEventListener('click', addTask);
    startSessionBtn.addEventListener('click', () => alert('Study session started! Good luck!'));

    // Initial fetch
    fetchTasks();
});
