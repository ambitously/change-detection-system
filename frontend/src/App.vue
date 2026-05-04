<template>
  <div class="app-container">
    <el-container>
      <!-- 侧边栏 -->
      <el-aside :width="isCollapse ? '72px' : '220px'" class="sidebar">
        <div class="logo">
          <span v-if="!isCollapse">遥感变化检测</span>
          <span v-else>CD</span>
        </div>
        <el-menu
          :default-active="activeMenu"
          :collapse="isCollapse"
          background-color="#0f0f1a"
          text-color="#94a3b8"
          active-text-color="#6366f1"
          @select="handleMenuSelect"
        >
          <el-menu-item index="/">
            <el-icon><HomeFilled /></el-icon>
            <template #title>首页</template>
          </el-menu-item>
          <el-menu-item index="/train">
            <el-icon><VideoPlay /></el-icon>
            <template #title>训练配置</template>
          </el-menu-item>
          <el-menu-item index="/analysis">
            <el-icon><DataAnalysis /></el-icon>
            <template #title>测试分析</template>
          </el-menu-item>
          <el-menu-item index="/inference">
            <el-icon><Search /></el-icon>
            <template #title>预测结果</template>
          </el-menu-item>
          <el-menu-item index="/visualize">
            <el-icon><Picture /></el-icon>
            <template #title>图片可视化</template>
          </el-menu-item>
          <el-menu-item index="/dataset">
            <el-icon><FolderOpened /></el-icon>
            <template #title>数据管理</template>
          </el-menu-item>
          <el-menu-item index="/model">
            <el-icon><Files /></el-icon>
            <template #title>模型管理</template>
          </el-menu-item>
          <el-menu-item index="/settings">
            <el-icon><Setting /></el-icon>
            <template #title>系统设置</template>
          </el-menu-item>
        </el-menu>
      </el-aside>

      <!-- 主内容区 -->
      <el-container>
        <el-header class="header">
          <div class="header-left">
            <el-button :icon="isCollapse ? Expand : Fold" @click="isCollapse = !isCollapse" />
          </div>
          <div class="header-center">
            <img :src="schoolBadge" class="header-badge" alt="校徽" />
          </div>
          <div class="header-right">
            <span class="path-info">日志: logs/ | 结果: vis/ | 配置: configs/</span>
          </div>
        </el-header>
        <el-main class="main-content">
          <router-view />
        </el-main>
      </el-container>
    </el-container>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import {
  HomeFilled, VideoPlay, DataAnalysis, Search,
  Picture, FolderOpened, Files, Setting,
  Fold, Expand
} from '@element-plus/icons-vue'

// 导入校徽图片（透明背景版本，适合所有主题）
import schoolBadge from './assets/校徽_透明.png'

const router = useRouter()
const route = useRoute()
const isCollapse = ref(false)

const activeMenu = computed(() => route.path)

const handleMenuSelect = (index: string) => {
  router.push(index)
}
</script>

<style scoped>
.app-container {
  height: 100vh;
  background: var(--gradient-bg);
  transition: background 0.5s ease;
}

.sidebar {
  background: var(--bg-secondary);
  backdrop-filter: blur(10px);
  border-right: 1px solid var(--border-color);
  transition: all 0.5s ease;
}

.logo {
  height: 70px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--gradient-primary);
  font-size: 18px;
  font-weight: bold;
  color: white;
  letter-spacing: 2px;
  transition: background 0.5s ease;
}

.logo-light {
  height: auto;
  min-height: 70px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--bg-secondary);
  padding: 8px;
  transition: all 0.5s ease;
}

.school-badge {
  width: 100%;
  height: auto;
  max-height: 200px;
  object-fit: contain;
  border-radius: 8px;
}

.el-menu {
  border-right: none;
  background: transparent !important;
}

.el-menu-item {
  margin: 6px 12px;
  border-radius: 10px;
  color: var(--text-secondary) !important;
  transition: all 0.4s cubic-bezier(0.25, 0.8, 0.25, 1);
  position: relative;
  overflow: hidden;
}

/* 收起状态下的菜单项样式 */
.el-menu--collapse .el-menu-item {
  margin: 6px 8px;
  padding: 0 !important;
  display: flex;
  justify-content: center;
  align-items: center;
}

.el-menu--collapse .el-menu-item .el-icon {
  margin: 0;
}

.el-menu--collapse .el-menu-item:hover {
  transform: none;
}

.el-menu-item::before {
  content: '';
  position: absolute;
  left: 0;
  top: 0;
  width: 3px;
  height: 100%;
  background: var(--gradient-primary);
  transform: scaleY(0);
  transition: transform 0.3s ease;
}

.el-menu-item:hover {
  background: var(--bg-card-hover) !important;
  color: var(--text-primary) !important;
  transform: translateX(8px);
}

.el-menu-item:hover::before {
  transform: scaleY(1);
}

.el-menu-item.is-active {
  background: var(--primary-color) !important;
  color: white !important;
  box-shadow: 0 0 20px var(--primary-color), 0 4px 15px rgba(0,0,0,0.2);
  transform: translateX(4px);
}

.el-menu-item.is-active::before {
  transform: scaleY(1);
  background: white;
}

.header {
  background: var(--bg-secondary);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--border-color);
  display: flex;
  align-items: center;
  justify-content: space-between;
  transition: all 0.5s ease;
  height: 70px;
}

.header-left {
  display: flex;
  align-items: center;
}

.header-center {
  flex: 1;
  display: flex;
  justify-content: center;
  align-items: center;
}

.header-badge {
  height: 60px;
  width: auto;
  object-fit: contain;
}

.header-right {
  color: var(--text-muted);
  font-size: 12px;
}

.path-info {
  color: var(--text-muted);
}

.main-content {
  background: transparent;
  padding: 20px;
  overflow-y: auto;
}

/* 滑动动画 */
.fade-slide-enter-active,
.fade-slide-leave-active {
  transition: all 0.3s ease;
}

.fade-slide-enter-from {
  opacity: 0;
  transform: translateX(20px);
}

.fade-slide-leave-to {
  opacity: 0;
  transform: translateX(-20px);
}

/* 按钮滑动效果 */
:deep(.el-button) {
  position: relative;
  overflow: hidden;
  transition: all 0.3s ease;
}

:deep(.el-button::after) {
  content: '';
  position: absolute;
  top: 50%;
  left: 50%;
  width: 0;
  height: 0;
  background: rgba(255, 255, 255, 0.2);
  border-radius: 50%;
  transform: translate(-50%, -50%);
  transition: width 0.6s ease, height 0.6s ease;
}

:deep(.el-button:active::after) {
  width: 200px;
  height: 200px;
}
</style>