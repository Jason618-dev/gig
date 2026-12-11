Page({
  data: {
    childName: '子文',
    stars: 12,
    streakDays: 5,
    completionRate: 67,
    tasks: [
      { id: 1, title: '数学练习 30 分钟', done: true },
      { id: 2, title: '英语阅读 20 分钟', done: true },
      { id: 3, title: '科学小实验', done: false }
    ],
    reward: '冰淇淋小奖励'
  },

  toggleTask(e) {
    const id = e.currentTarget.dataset.id
    const tasks = this.data.tasks.map(item => {
      if (item.id === id) {
        return { ...item, done: !item.done }
      }
      return item
    })

    const doneCount = tasks.filter(item => item.done).length
    const completionRate = Math.round(doneCount / tasks.length * 100)

    this.setData({
      tasks,
      completionRate
    })
  }
})