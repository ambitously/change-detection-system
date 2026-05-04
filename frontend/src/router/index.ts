import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'Home',
      component: () => import('../views/Home.vue'),
    },
    {
      path: '/train',
      name: 'Train',
      component: () => import('../views/Train.vue'),
    },
    {
      path: '/analysis',
      name: 'Analysis',
      component: () => import('../views/Analysis.vue'),
    },
    {
      path: '/inference',
      name: 'Inference',
      component: () => import('../views/Inference.vue'),
    },
    {
      path: '/visualize',
      name: 'Visualize',
      component: () => import('../views/Visualize.vue'),
    },
    {
      path: '/dataset',
      name: 'Dataset',
      component: () => import('../views/Dataset.vue'),
    },
    {
      path: '/model',
      name: 'Model',
      component: () => import('../views/Model.vue'),
    },
    {
      path: '/settings',
      name: 'Settings',
      component: () => import('../views/Settings.vue'),
    },
  ],
})

export default router