from reconcile import reconcile
day='2026-12-15'
def doc(n=2,official=True,**kw):
    return dict(city='kyiv',dates=[day],count=n,official=official,url='a',observed=day,**kw)
def check(*versions):
    return reconcile({i:v for i,v in enumerate(versions)},day)[0]
assert len(check([doc()],[doc()]))==1
assert not check([doc(1)],[doc(2)])
assert not check([doc(None)])
assert not check([doc(2,False,publisher='a',origin='npu')],[doc(2,False,publisher='b',origin='npu')])
assert check([doc(2,False,publisher='a',origin='a')],[doc(2,False,publisher='b',origin='b')])
assert check([doc(),doc(3)])['kyiv',day]['count']==3
assert not check([dict(doc(),dates=[])])
assert not check([dict(doc(),dates=['2027-01-01'])])
print('8 reconciliation checks passed')
