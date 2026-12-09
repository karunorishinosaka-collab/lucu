// お休みカレンダー（holidays.json）を表示する。インスタのカレンダーから毎日自動で更新（20261210-01）
(function(){
  function p2(n){return (n<10?"0":"")+n;}
  function jst(){var d=new Date(Date.now()+(new Date().getTimezoneOffset()+540)*60000);return d;}
  window.lucuHol=fetch("holidays.json?"+Date.now()).then(function(r){return r.json();}).then(function(H){
    var t=jst(),key=t.getFullYear()+"-"+p2(t.getMonth()+1)+"-"+p2(t.getDate());
    H.today=key;H.todayOff=H.days[key]||"";
    var out=[];
    H.months.forEach(function(m){
      var y=+m.slice(0,4),mo=+m.slice(5,7);
      var offs=Object.keys(H.days).filter(function(k){return k.slice(0,7)===m;}).sort();
      if(!offs.length)return;
      var plain=[],sp={};
      offs.forEach(function(k){var d=+k.slice(8),lab=H.days[k];if(lab==="お休み")plain.push(d);else{(sp[lab]=sp[lab]||[]).push(d);}});
      var s=mo+"月のお休み："+(plain.length?plain.join("・")+"日":"");
      Object.keys(sp).forEach(function(lab){var a=sp[lab];var txt=a.length>2&&a[a.length-1]-a[0]===a.length-1?a[0]+"日〜"+a[a.length-1]+"日":a.join("・")+"日";s+=(plain.length||s.slice(-1)!=="："?"、":"")+txt+"は"+lab;});
      out.push(s);
    });
    H.lines=out;return H;
  }).catch(function(){return null;});
})();
