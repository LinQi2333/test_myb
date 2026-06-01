<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from "vue";

import { api, clearToken, getToken, setToken } from "./api";
import type { AccountAnalysis, GachaRecord, GameAccount, PoolType, User } from "./types";

const poolLabels: Record<PoolType, string> = {
  featured_character: "角色活动",
  featured_weapon: "武器活动",
  standard_character: "常驻角色",
  standard_weapon: "常驻武器",
  beginner: "新手",
  other: "其他",
};

const user = ref<User | null>(null);
const accounts = ref<GameAccount[]>([]);
const selectedAccountId = ref<number | null>(null);
const records = ref<GachaRecord[]>([]);
const analysis = ref<AccountAnalysis | null>(null);
const authMode = ref<"login" | "register">("login");
const loading = ref(false);
const error = ref("");

const authForm = reactive({
  username: "",
  email: "",
  password: "",
});

const accountForm = reactive({
  nickname: "",
  uid: "",
  server: "cn" as "cn" | "global",
  note: "",
});

const recordForm = reactive({
  pool_type: "featured_character" as PoolType,
  item_name: "",
  rarity: 4 as 3 | 4 | 5,
  pulled_at: new Date().toISOString().slice(0, 16),
  pull_index: 1,
  external_id: "",
});
const syncForm = reactive({
  recordUrl: "",
});
const syncResult = ref("");

const selectedAccount = computed(() => accounts.value.find((item) => item.id === selectedAccountId.value) ?? null);

async function withLoading(action: () => Promise<void>) {
  loading.value = true;
  error.value = "";
  try {
    await action();
  } catch (err) {
    error.value = err instanceof Error ? err.message : "操作失败";
  } finally {
    loading.value = false;
  }
}

async function submitAuth() {
  await withLoading(async () => {
    const result =
      authMode.value === "login"
        ? await api.login(authForm.username, authForm.password)
        : await api.register(authForm.username, authForm.email, authForm.password);
    setToken(result.token);
    user.value = result.user;
    await loadAccounts();
  });
}

function logout() {
  clearToken();
  user.value = null;
  accounts.value = [];
  selectedAccountId.value = null;
  records.value = [];
  analysis.value = null;
}

async function loadAccounts() {
  accounts.value = await api.listAccounts();
  if (!selectedAccountId.value && accounts.value.length > 0) {
    selectedAccountId.value = accounts.value[0].id;
  }
}

async function addAccount() {
  await withLoading(async () => {
    const created = await api.createAccount(accountForm);
    accounts.value = [created, ...accounts.value];
    selectedAccountId.value = created.id;
    accountForm.nickname = "";
    accountForm.uid = "";
    accountForm.note = "";
  });
}

async function addRecord() {
  if (!selectedAccountId.value) return;
  await withLoading(async () => {
    await api.createRecord({
      account: selectedAccountId.value as number,
      pool_type: recordForm.pool_type,
      item_name: recordForm.item_name,
      rarity: recordForm.rarity,
      pulled_at: new Date(recordForm.pulled_at).toISOString(),
      pull_index: recordForm.pull_index,
      external_id: recordForm.external_id,
    });
    recordForm.item_name = "";
    recordForm.pull_index += 1;
    await loadSelectedAccountData();
    await loadAccounts();
  });
}

async function syncWuwaRecords() {
  if (!selectedAccountId.value) return;
  await withLoading(async () => {
    const result = await api.syncWuwaRecords(selectedAccountId.value as number, syncForm.recordUrl);
    syncResult.value = `新增 ${result.created} 条，跳过 ${result.skipped} 条`;
    syncForm.recordUrl = "";
    await loadSelectedAccountData();
    await loadAccounts();
  });
}

async function loadSelectedAccountData() {
  if (!selectedAccountId.value) {
    records.value = [];
    analysis.value = null;
    return;
  }
  const [nextRecords, nextAnalysis] = await Promise.all([
    api.listRecords(selectedAccountId.value),
    api.getAnalysis(selectedAccountId.value),
  ]);
  records.value = nextRecords;
  analysis.value = nextAnalysis;
  const maxIndex = Math.max(0, ...nextRecords.map((item) => item.pull_index));
  recordForm.pull_index = maxIndex + 1;
}

watch(selectedAccountId, () => {
  void withLoading(loadSelectedAccountData);
});

onMounted(() => {
  if (!getToken()) return;
  void withLoading(async () => {
    user.value = await api.me();
    await loadAccounts();
  });
});
</script>

<template>
  <main class="app-shell">
    <section v-if="!user" class="auth-panel">
      <div>
        <p class="eyebrow">Wuthering Waves Gacha Lab</p>
        <h1>鸣潮抽卡欧非分析系统</h1>
        <p class="intro">绑定多个游戏账号，记录抽卡历史，自动计算五星出货、保底进度和欧非评级。</p>
      </div>

      <form class="auth-form" @submit.prevent="submitAuth">
        <div class="segmented">
          <button type="button" :class="{ active: authMode === 'login' }" @click="authMode = 'login'">登录</button>
          <button type="button" :class="{ active: authMode === 'register' }" @click="authMode = 'register'">注册</button>
        </div>
        <label>
          用户名
          <input v-model.trim="authForm.username" required autocomplete="username" />
        </label>
        <label v-if="authMode === 'register'">
          邮箱
          <input v-model.trim="authForm.email" type="email" autocomplete="email" />
        </label>
        <label>
          密码
          <input v-model="authForm.password" required type="password" autocomplete="current-password" minlength="8" />
        </label>
        <button class="primary" :disabled="loading">{{ authMode === "login" ? "登录" : "注册并登录" }}</button>
        <p v-if="error" class="error">{{ error }}</p>
      </form>
    </section>

    <template v-else>
      <header class="topbar">
        <div>
          <p class="eyebrow">Analysis Console</p>
          <h1>鸣潮抽卡欧非分析</h1>
        </div>
        <div class="user-box">
          <span>{{ user.username }}</span>
          <button @click="logout">退出</button>
        </div>
      </header>

      <section class="layout">
        <aside class="sidebar">
          <h2>游戏账号</h2>
          <form class="stack" @submit.prevent="addAccount">
            <input v-model.trim="accountForm.nickname" required placeholder="账号昵称" />
            <input v-model.trim="accountForm.uid" required placeholder="游戏 UID" />
            <select v-model="accountForm.server">
              <option value="cn">国服</option>
              <option value="global">国际服</option>
            </select>
            <input v-model.trim="accountForm.note" placeholder="备注" />
            <button class="primary" :disabled="loading">绑定账号</button>
          </form>

          <div class="account-list">
            <button
              v-for="account in accounts"
              :key="account.id"
              :class="{ active: account.id === selectedAccountId }"
              @click="selectedAccountId = account.id"
            >
              <strong>{{ account.nickname }}</strong>
              <span>{{ account.uid }} · {{ account.server === "cn" ? "国服" : "国际服" }}</span>
              <small>{{ account.record_count }} 条记录</small>
            </button>
          </div>
        </aside>

        <section class="content">
          <div v-if="!selectedAccount" class="empty-state">先绑定一个游戏账号。</div>

          <template v-else>
            <div class="account-heading">
              <div>
                <p class="eyebrow">{{ selectedAccount.uid }}</p>
                <h2>{{ selectedAccount.nickname }}</h2>
              </div>
              <span class="luck-badge">{{ analysis?.luck_label ?? "暂无数据" }}</span>
            </div>

            <section class="metrics">
              <article>
                <span>总抽数</span>
                <strong>{{ analysis?.total_pulls ?? 0 }}</strong>
              </article>
              <article>
                <span>五星数量</span>
                <strong>{{ analysis?.rarity.five_star ?? 0 }}</strong>
              </article>
              <article>
                <span>五星平均抽</span>
                <strong>{{ analysis?.average_five_star_pity ?? "-" }}</strong>
              </article>
              <article>
                <span>距上次五星</span>
                <strong>{{ analysis?.pulls_since_last_five ?? 0 }}</strong>
              </article>
            </section>

            <section class="analysis-band">
              <div>
                <div class="progress-meta">
                  <span>五星保底进度</span>
                  <b>{{ analysis?.pity_progress ?? 0 }}%</b>
                </div>
                <div class="progress">
                  <div :style="{ width: `${analysis?.pity_progress ?? 0}%` }"></div>
                </div>
              </div>
              <div class="score">
                <span>欧非分</span>
                <strong>{{ analysis?.luck_score ?? 0 }}</strong>
              </div>
            </section>

            <section class="workspace">
              <form class="sync-form" @submit.prevent="syncWuwaRecords">
                <h3>自动同步抽卡记录</h3>
                <textarea
                  v-model.trim="syncForm.recordUrl"
                  required
                  rows="4"
                  placeholder="粘贴游戏内唤取记录页面链接"
                ></textarea>
                <button class="primary" :disabled="loading">同步当前链接</button>
                <p v-if="syncResult" class="sync-result">{{ syncResult }}</p>
              </form>

              <form class="record-form" @submit.prevent="addRecord">
                <h3>新增抽卡记录</h3>
                <select v-model="recordForm.pool_type">
                  <option v-for="(label, value) in poolLabels" :key="value" :value="value">{{ label }}</option>
                </select>
                <input v-model.trim="recordForm.item_name" required placeholder="物品/角色名称" />
                <div class="inline-fields">
                  <select v-model.number="recordForm.rarity">
                    <option :value="3">三星</option>
                    <option :value="4">四星</option>
                    <option :value="5">五星</option>
                  </select>
                  <input v-model.number="recordForm.pull_index" required min="1" type="number" />
                </div>
                <input v-model="recordForm.pulled_at" required type="datetime-local" />
                <input v-model.trim="recordForm.external_id" placeholder="外部记录 ID（可选）" />
                <button class="primary" :disabled="loading">保存记录</button>
              </form>

              <div class="record-table">
                <h3>最近记录</h3>
                <table>
                  <thead>
                    <tr>
                      <th>序号</th>
                      <th>名称</th>
                      <th>星级</th>
                      <th>卡池</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="record in records.slice(0, 12)" :key="record.id">
                      <td>{{ record.pull_index }}</td>
                      <td>{{ record.item_name }}</td>
                      <td>{{ record.rarity }}★</td>
                      <td>{{ poolLabels[record.pool_type] }}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </section>
          </template>
        </section>
      </section>
    </template>
  </main>
</template>
