import base64
import hashlib
import unittest
from datetime import datetime, timezone, timedelta
from html import escape
from unittest.mock import Mock
import sevastopol_reserve as r

T = datetime(2026,1,1,12,tzinfo=timezone.utc)
def t(m): return T+timedelta(minutes=m)
def primary(i,m,k):
    return {"id":i,"at":t(m).isoformat(),"url":f"https://t.me/razvozhaev/{i}",
            "text":"Внимание всем! Воздушная тревога!" if k=="start" else "Отбой воздушной тревоги"}
def reserve(i,m,k):
    text={"start":"⚡️ Внимание всем! Воздушная тревога! Следим за ситуацией 👉 https://max.ru/sevinfo92",
          "end":"✅ ✅ ✅ Отбой воздушной тревоги Следим за ситуацией 👉 https://max.ru/sevinfo92",
          "other":"🚌 В связи с действием сигнала «Воздушная тревога» транспорт задерживается"}[k]
    return (i,m,text)
def page(rows, url=r.URL, channel=r.CHANNEL):
    raw=("<html><body>"+"".join(
        f'<div class="tgme_widget_message_wrap"><div class="tgme_widget_message" data-post="{channel}/{i}">'
        f'<div class="tgme_widget_message_text">{escape(text)}</div><time datetime="{t(m).isoformat()}"></time></div></div>'
        for i,m,text in rows)+"</body></html>").encode()
    return {"url":url,"started_at":t(61).isoformat(),"captured_at":t(62).isoformat(),
            "body_base64":base64.b64encode(raw).decode(),"body_sha256":hashlib.sha256(raw).hexdigest()}
def missing_end():
    return {"type":"missing_end_before_new_start","start_id":1,"next_start_id":2,
            "start":primary(1,10,"start"),"next_start":primary(2,30,"start")}
def missing_start():
    return {"type":"orphan_end","end_id":3,"end":primary(3,30,"end")}
def closed():
    return {"start":t(-10).isoformat(),"end":t(10).isoformat(),
            "end_url":"https://t.me/razvozhaev/1"}
def rows():
    return [reserve(1,-5,"other"),reserve(2,10,"start"),reserve(3,20,"end"),reserve(4,30,"start")]

class TestReserve(unittest.TestCase):
    def run_it(self, anomalies=(), pair_list=(), state="verified", responses=None):
        collector=Mock(return_value=responses if responses is not None else [page(rows())])
        result=r.recover(primary_state=state,anomalies=anomalies,pairs=pair_list,previous=t(0),
                         checked=t(60),collector=collector,clock=lambda:t(65))
        self.assertIs(result["publication_allowed"],False)
        return result,collector
    def test_normal_no_fetch(self):
        x,m=self.run_it()
        self.assertEqual(x["status"],"PRIMARY_OK_NO_RESERVE_REQUEST")
        m.assert_not_called()
    def test_open_never_fetch(self):
        x,m=self.run_it([{"type":"open_start","start":primary(1,20,"start")}])
        m.assert_not_called()
    def test_old_anomaly_no_fetch(self):
        a=missing_end()
        a["start"],a["next_start"]=primary(1,-30,"start"),primary(2,-10,"start")
        x,m=self.run_it([a]);m.assert_not_called()
    def test_anchored_missing_end(self):
        x,m=self.run_it([missing_end()])
        m.assert_called_once()
        self.assertEqual(x["status"],"ANCHORED_CANDIDATE_REVIEW_REQUIRED")
        self.assertEqual(x["proposals"][0]["end"],t(20).isoformat())
        self.assertEqual(len(x["proposals"][0]["reserve_evidence"]),3)
    def test_anchored_missing_start(self):
        x,m=self.run_it([missing_start()],[closed()],responses=[page([
            reserve(1,-5,"other"),reserve(2,10,"end"),reserve(3,20,"start"),reserve(4,30,"end")])])
        self.assertEqual(x["status"],"ANCHORED_CANDIDATE_REVIEW_REQUIRED")
        self.assertEqual(x["proposals"][0]["start"],t(20).isoformat())
    def test_connection_outage_does_not_promote(self):
        x,m=self.run_it(state="fetch_failed")
        m.assert_called_once()
        self.assertEqual(x["status"],"PRIMARY_OUTAGE_REVIEW_REQUIRED")
        self.assertEqual(x["proposals"],[])
    def test_continuity_outage_does_not_promote(self):
        x,m=self.run_it([missing_end()],state="continuity_failed")
        self.assertEqual(x["status"],"PRIMARY_OUTAGE_REVIEW_REQUIRED")
    def test_extra_signal_fails(self):
        altered=rows();altered.insert(3,reserve(9,24,"end"))
        # distinct monotonic IDs
        altered=[(i+1,m,txt) for i,(_,m,txt) in enumerate(altered)]
        x,_=self.run_it([missing_end()],responses=[page(altered)])
        self.assertEqual(x["status"],"RESERVE_BLOCKED")
    def test_two_anomalies_block(self):
        x,_=self.run_it([missing_end(),missing_start()])
        self.assertEqual(x["status"],"AMBIGUOUS_PRIMARY_ANOMALIES")
    def test_overlap_block(self):
        x,_=self.run_it([missing_end()],[{"start":t(15).isoformat(),"end":t(25).isoformat()}])
        self.assertEqual(x["status"],"RESERVE_BLOCKED")
    def test_wrong_channel(self):
        x,_=self.run_it([missing_end()],responses=[page(rows(),channel="other")])
        self.assertEqual(x["status"],"RESERVE_BLOCKED")
    def test_tampered_body(self):
        p=page(rows());p["body_sha256"]="0"*64
        x,_=self.run_it([missing_end()],responses=[p]);self.assertEqual(x["status"],"RESERVE_BLOCKED")
    def test_unreached_cutoff(self):
        x,_=self.run_it([missing_end()],responses=[page(rows()[1:])])
        self.assertEqual(x["status"],"RESERVE_BLOCKED")
    def test_pagination_mismatch(self):
        x,_=self.run_it([missing_end()],responses=[page(rows()),page(rows(),r.URL+"?before=999")])
        self.assertEqual(x["status"],"RESERVE_BLOCKED")
    def test_false_positive_news(self):
        self.assertIsNone(r.kind(rows()[0][2]))
    def test_generic_uav_rejected(self):
        self.assertIsNone(r.kind("Беспилотная опасность!"))
    def test_missing_anchor_blocked(self):
        x,_=self.run_it([missing_end()],responses=[page([reserve(1,-5,"other"),reserve(2,20,"end"),reserve(3,30,"start")])])
        self.assertEqual(x["status"],"RESERVE_BLOCKED")
    def test_failed_reserve(self):
        m=Mock(side_effect=OSError("network"))
        x=r.recover(primary_state="fetch_failed",anomalies=[],pairs=[],previous=t(0),checked=t(60),collector=m)
        self.assertEqual(x["status"],"RESERVE_BLOCKED")
    def test_ambiguous_nearby_start(self):
        x,_=self.run_it([missing_end()],responses=[page([reserve(1,-5,"other"), reserve(2,9,"start"), reserve(3,10,"start"), reserve(4,20,"end"), reserve(5,30,"start")])])
        self.assertEqual(x["status"],"RESERVE_BLOCKED")

if __name__=="__main__":
    unittest.main(verbosity=2)
