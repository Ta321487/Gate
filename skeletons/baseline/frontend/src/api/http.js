import axios from 'axios'
import router from '../router'
import { schemaLabels } from '../utils/domainSchema.js'
import { notifyFail } from '../utils/notify.js'
import {
  isAccountDisabledPayload,
  isAccountLockedPayload,
  isUnauthorizedPayload,
  kickToLogin,
} from '../utils/session.js'

function lockedMessage(body) {
  const fromLabels = (schemaLabels()?.accountLockedHint || '').trim()
  return body?.message || fromLabels || '尝试次数过多，请稍后再登录'
}

const http = axios.create({ baseURL: '/', timeout: 15000, withCredentials: true })

http.interceptors.response.use(
  (res) => {
    const body = res.data
    if (body && typeof body.code === 'number' && body.code !== 0) {
      if (isAccountLockedPayload(body)) {
        notifyFail(lockedMessage(body))
        return Promise.reject(body)
      }
      if (isAccountDisabledPayload(body)) {
        if (localStorage.getItem('token')) {
          kickToLogin(router, body.message || '账号已停用，请联系管理员')
        } else {
          notifyFail(body.message || '账号已停用，请联系管理员')
        }
        return Promise.reject(body)
      }
      if (isUnauthorizedPayload(body)) {
        // 游客本来就没 token：静默失败，禁止踢登录（否则逛详情误打足迹等会整页跳登录）
        if (localStorage.getItem('token')) {
          kickToLogin(router, body.message || '登录已失效，请重新登录')
        }
        return Promise.reject(body)
      }
      notifyFail(body.message || '请求失败')
      return Promise.reject(body)
    }
    return body
  },
  (err) => {
    const status = err.response?.status
    const body = err.response?.data
    if (isAccountLockedPayload(body)) {
      notifyFail(lockedMessage(body))
      return Promise.reject(err)
    }
    if (isAccountDisabledPayload(body) || status === 401 || isUnauthorizedPayload(body)) {
      if (isAccountDisabledPayload(body) && !localStorage.getItem('token')) {
        notifyFail(body?.message || '账号已停用，请联系管理员')
        return Promise.reject(err)
      }
      // 仅本地仍挂着 token 时踢登录；游客无 token 遇 401/40100 静默失败
      if (localStorage.getItem('token')) {
        kickToLogin(router, body?.message || '登录已失效，请重新登录')
      }
      return Promise.reject(err)
    }
    notifyFail(err.message || '网络错误')
    return Promise.reject(err)
  }
)

export default http
