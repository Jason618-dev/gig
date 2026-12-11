Page({
  data: {
    goalTitle: '',
    goalDesc: '',
    goals: [
      {
        id: 1,
        title: '阅读 10 本课外书',
        desc: '每天阅读 20 分钟，读完后简单复述',
        progress: 30
      },
      {
        id: 2,
        title: '数学口算更熟练',
        desc: '每天完成一页口算练习',
        progress: 45
      }
    ]
  },

  onTitleInput(e) {
    this.setData({ goalTitle: e.detail.value })
  },

  onDescInput(e) {
    this.setData({ goalDesc: e.detail.value })
  },

  addGoal() {
    const title = this.data.goalTitle.trim()
    const desc = this.data.goalDesc.trim()

    if (!title) {
      wx.showToast({
        title: '先写目标名称',
        icon: 'none'
      })
      return
    }

    const newGoal = {
      id: Date.now(),
      title,
      desc: desc || '暂时没有备注',
      progress: 0
    }

    this.setData({
      goals: [newGoal, ...this.data.goals],
      goalTitle: '',
      goalDesc: ''
    })

    wx.showToast({
      title: '目标已添加',
      icon: 'success'
    })
  }
})