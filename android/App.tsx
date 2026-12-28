import { useEffect, useRef, useState } from "react";
import { Button, FlatList, KeyboardAvoidingView, StyleSheet, Switch, Text, TextInput, View } from "react-native";
import { SafeAreaProvider, SafeAreaView } from "react-native-safe-area-context";
import * as SecureStore from "expo-secure-store";
import * as Speech from "expo-speech";
import * as ImagePicker from "expo-image-picker";
import * as Notifications from "expo-notifications";
import { AudioModule, RecordingPresets, setAudioModeAsync, useAudioRecorder } from "expo-audio";

Notifications.setNotificationHandler({
  handleNotification: async () => ({ shouldShowBanner: true, shouldShowList: true, shouldPlaySound: true, shouldSetBadge: false }),
});

const toBase64 = async (uri: string) => {
  const blob = await (await fetch(uri)).blob();
  return new Promise<string>((ok, fail) => {
    const reader = new FileReader();
    reader.onload = () => ok(String(reader.result).split(",")[1]);
    reader.onerror = fail;
    reader.readAsDataURL(blob);
  });
};

type Msg = { role: "You" | "AURIX" | "Error"; text: string };

export default function App() {
  const [url, setUrl] = useState("");
  const [token, setToken] = useState("");
  const [setup, setSetup] = useState(true);
  const [draft, setDraft] = useState("");
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [busy, setBusy] = useState(false);
  const [speak, setSpeak] = useState(true);
  const [note, setNote] = useState("");
  const [laptop, setLaptop] = useState(false);
  const [ask, setAsk] = useState<{ id: string; description: string } | null>(null);
  const recorder = useAudioRecorder(RecordingPresets.HIGH_QUALITY);
  const [recording, setRecording] = useState(false);
  const session = useRef<string | null>(null);

  useEffect(() => {
    Promise.all([SecureStore.getItemAsync("url"), SecureStore.getItemAsync("token")]).then(([u, t]) => {
      if (u && t) { setUrl(u); setToken(t); setSetup(false); }
    });
  }, []);

  async function call(path: string, body?: object) {
    const r = await fetch(url + path, {
      method: body ? "POST" : "GET",
      headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
      body: body ? JSON.stringify(body) : undefined,
    });
    const data = await r.json().catch(() => null);
    if (!r.ok || !data) throw new Error(typeof data?.detail === "string" ? data.detail : "Request failed.");
    return data;
  }

  async function connect() {
    if (!url.startsWith("https://")) return setNote("The address must start with https://");
    try {
      await call("/health");
      await SecureStore.setItemAsync("url", url);
      await SecureStore.setItemAsync("token", token);
      setNote(""); setSetup(false);
    } catch (e) { setNote((e as Error).message); }
  }

  async function send() {
    const text = draft.trim();
    if (!text || busy) return;
    Speech.stop();
    const reminder = !laptop && text.match(/^remind me in (\d{1,4}) (minute|hour)s? to (.+)$/i);
    if (reminder) return remind(+reminder[1] * (reminder[2].toLowerCase() === "hour" ? 3600 : 60), reminder[3]);
    setDraft(""); setAsk(null); setBusy(true);
    setMsgs(m => [...m, { role: "You", text }]);
    try {
      if (laptop) {
        setAsk(await call("/command", { text }));
        return;
      }
      const r = await call("/chat", { message: text, session_id: session.current });
      session.current = r.session_id;
      setMsgs(m => [...m, { role: "AURIX", text: r.reply }]);
      if (speak) Speech.speak(r.reply.split("\nSources:")[0]);
    } catch (e) {
      setMsgs(m => [...m, { role: "Error", text: (e as Error).message }]);
    } finally { setBusy(false); }
  }

  async function run() {
    if (!ask) return;
    const { id } = ask;
    setAsk(null);
    try {
      const r = await call(`/command/${id}/confirm`, {});
      setMsgs(m => [...m, { role: "AURIX", text: r.result }]);
    } catch (e) {
      setMsgs(m => [...m, { role: "Error", text: (e as Error).message }]);
    }
  }

  const fail = (e: unknown) => setMsgs(m => [...m, { role: "Error", text: (e as Error).message }]);

  async function remind(seconds: number, body: string) {
    try {
      await Notifications.setNotificationChannelAsync("reminders", { name: "Reminders", importance: Notifications.AndroidImportance.HIGH });
      if (!(await Notifications.requestPermissionsAsync()).granted) throw new Error("Notifications are not allowed.");
      await Notifications.scheduleNotificationAsync({
        content: { title: "AURIX reminder", body },
        trigger: { type: Notifications.SchedulableTriggerInputTypes.TIME_INTERVAL, seconds, channelId: "reminders" },
      });
      setDraft("");
      setMsgs(m => [...m, { role: "AURIX", text: `Reminder set: ${body}` }]);
    } catch (e) { fail(e); }
  }

  async function talk() {
    try {
      if (!recording) {
        if (!(await AudioModule.requestRecordingPermissionsAsync()).granted) throw new Error("Microphone is not allowed.");
        Speech.stop();
        await setAudioModeAsync({ allowsRecording: true, playsInSilentMode: true });
        await recorder.prepareToRecordAsync();
        recorder.record();
        return setRecording(true);
      }
      setRecording(false); setBusy(true);
      await recorder.stop();
      await setAudioModeAsync({ allowsRecording: false });
      const r = await call("/transcribe", { data: await toBase64(recorder.uri!) });
      setDraft(r.text); // check it, then press Send
    } catch (e) { fail(e); } finally { setBusy(false); }
  }

  async function photo() {
    try {
      if (!(await ImagePicker.requestCameraPermissionsAsync()).granted) throw new Error("Camera is not allowed.");
      const shot = await ImagePicker.launchCameraAsync({ base64: true, quality: 0.3 });
      if (shot.canceled || !shot.assets[0].base64) return;
      const prompt = draft.trim() || "What is in this photo?";
      setBusy(true); setDraft("");
      setMsgs(m => [...m, { role: "You", text: `[photo] ${prompt}` }]);
      const r = await call("/vision", { data: shot.assets[0].base64, prompt });
      setMsgs(m => [...m, { role: "AURIX", text: r.reply }]);
      if (speak) Speech.speak(r.reply);
    } catch (e) { fail(e); } finally { setBusy(false); }
  }

  const input = (value: string, onChange: (v: string) => void, hint: string, extra = {}) => (
    <TextInput style={s.input} value={value} onChangeText={onChange} placeholder={hint}
      placeholderTextColor="#aaa6d0" autoCapitalize="none" {...extra} />
  );

  return (
    <SafeAreaProvider>
      <SafeAreaView style={s.screen}>
        <KeyboardAvoidingView style={s.fill} behavior="padding">
          <Text style={s.title}>AURIX</Text>
          {setup ? <View style={s.gap}>
            {input(url, v => setUrl(v.trim().replace(/\/+$/, "")), "https://your-laptop.ts.net")}
            {input(token, v => setToken(v.trim()), "Access token", { secureTextEntry: true })}
            <Button title="Connect" onPress={connect} />
            <Text style={s.text}>{note}</Text>
          </View> : <>
            <View style={s.row}>
              <Text style={s.text}>Speak replies</Text>
              <Switch value={speak} onValueChange={v => { setSpeak(v); if (!v) Speech.stop(); }} />
              <Button title="Stop" onPress={() => Speech.stop()} />
              <Button title="Connection" onPress={() => setSetup(true)} />
            </View>
            <FlatList style={s.fill} data={msgs} keyExtractor={(_, i) => String(i)}
              renderItem={({ item }) => <Text style={s.msg} selectable>{item.role}: {item.text}</Text>} />
            {ask && <View style={s.row}>
              <Text style={s.msg}>Run on laptop: {ask.description}?</Text>
              <Button title="Run" onPress={run} />
              <Button title="Cancel" onPress={() => setAsk(null)} />
            </View>}
            <View style={s.row}>
              <Text style={s.text}>Laptop command</Text>
              <Switch value={laptop} onValueChange={v => { setLaptop(v); setAsk(null); }} />
            </View>
            {input(draft, setDraft, laptop ? "Open notepad" : "Message AURIX", { onSubmitEditing: send, autoCapitalize: "sentences" })}
            <Button title={busy ? "Thinking" : "Send"} disabled={busy} onPress={send} />
            <View style={s.row}>
              <Button title={recording ? "Stop recording" : "Talk"} disabled={busy} onPress={talk} />
              <Button title="Camera" disabled={busy || recording} onPress={photo} />
            </View>
          </>}
        </KeyboardAvoidingView>
      </SafeAreaView>
    </SafeAreaProvider>
  );
}

const s = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#17153a", padding: 16 },
  fill: { flex: 1 }, gap: { gap: 12 },
  row: { flexDirection: "row", alignItems: "center", gap: 8 },
  title: { color: "#eeeaff", fontSize: 26, fontWeight: "600", marginBottom: 12 },
  text: { color: "#eeeaff" },
  msg: { color: "#eeeaff", fontSize: 16, marginVertical: 6 },
  input: { color: "#eeeaff", borderWidth: 1, borderColor: "#3d3878", borderRadius: 8, padding: 12, marginVertical: 8 },
});
