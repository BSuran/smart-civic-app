import * as ImagePicker from 'expo-image-picker';
import * as Location from 'expo-location';
import { useState } from 'react';
import { ActivityIndicator, Alert, Image, KeyboardAvoidingView, Platform, ScrollView, StyleSheet, Text, TextInput, TouchableOpacity, View } from 'react-native';

export default function App() {
  const [currentScreen, setCurrentScreen] = useState('login'); 
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [userId, setUserId] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);  
  const [imageUri, setImageUri] = useState(null);
  const [imageBase64, setImageBase64] = useState(null);
  const [locationText, setLocationText] = useState('');
  const [description, setDescription] = useState('');
  const [loadingLocation, setLoadingLocation] = useState(false);
  const [otp, setOtp] = useState('');
  const [showOtpField, setShowOtpField] = useState(false);
  const [myReports, setMyReports] = useState([]);
  const [loadingReports, setLoadingReports] = useState(false);

  // CHANGE THIS IF YOUR MAC'S IP ADDRESS CHANGES!
  const SERVER_URL = 'http://192.168.1.5:5001';

  const handleRegister = async () => {
    if (!email || !password) return Alert.alert("Error", "Enter email and password.");
    try {
      const response = await fetch(`${SERVER_URL}/register`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password, role: 'citizen' })
      });
      const result = await response.json();
      if (result.status === 'success') {
        Alert.alert("Welcome!", "Account created. Please log in.");
        setCurrentScreen('login');
      } else Alert.alert("Error", result.message);
    } catch (error) { Alert.alert("Error", "Network error."); }
  };

  // 1. Ask the server to send the email
  const requestOtp = async () => {
    if (!email) return Alert.alert("Error", "Please enter an email.");
    setIsSubmitting(true);
    try {
      const response = await fetch(`${SERVER_URL}/send_otp`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email })
      });
      const result = await response.json();
      if (result.status === 'success') {
        setShowOtpField(true); // Reveal the OTP input box!
        Alert.alert("Sent!", "Check your email for the 6-digit code.");
      } else Alert.alert("Error", "Could not send email.");
    } catch (e) {
      Alert.alert("Error", "Network connection failed.");
    } finally { setIsSubmitting(false); }
  };

  // 2. Send the code back to the server to verify
  const verifyOtp = async () => {
    if (!otp) return Alert.alert("Error", "Please enter the code.");
    setIsSubmitting(true);
    try {
      const response = await fetch(`${SERVER_URL}/verify_otp`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, otp })
      });
      const result = await response.json();
      if (result.status === 'success') {
        setUserId(result.user_id);
        setCurrentScreen('main'); // Let them in!
      } else Alert.alert("Access Denied", "Incorrect verification code.");
    } catch (e) {
      Alert.alert("Error", "Network connection failed.");
    } finally { setIsSubmitting(false); }
  };

  const fetchMyReports = async () => {
    setCurrentScreen('my_reports');
    setLoadingReports(true);
    try {
      const response = await fetch(`${SERVER_URL}/my_reports/${userId}`);
      const result = await response.json();
      if (result.status === 'success') { setMyReports(result.reports); }
    } catch (error) { Alert.alert("Error", "Could not fetch reports."); } 
    finally { setLoadingReports(false); }
  };

  const takePhoto = async () => {
    const { granted } = await ImagePicker.requestCameraPermissionsAsync();
    if (!granted) return Alert.alert("Error", "Camera access needed.");
    const result = await ImagePicker.launchCameraAsync({ allowsEditing: true, aspect: [4, 3], quality: 0.5, base64: true });
    if (!result.canceled) {
      setImageUri(result.assets[0].uri); 
      setImageBase64(result.assets[0].base64); 
    }
  };

  const getLocation = async () => {
    setLoadingLocation(true);
    let { status } = await Location.requestForegroundPermissionsAsync();
    if (status !== 'granted') { Alert.alert("Error", "Location access needed."); setLoadingLocation(false); return; }
    try {
      let loc = await Location.getCurrentPositionAsync({});
      let geocode = await Location.reverseGeocodeAsync({ latitude: loc.coords.latitude, longitude: loc.coords.longitude });
      if (geocode.length > 0) setLocationText(`${geocode[0].name ? geocode[0].name + ', ' : ''}${geocode[0].city}`);
      else setLocationText(`Lat: ${loc.coords.latitude}, Lon: ${loc.coords.longitude}`);
    } catch (error) { Alert.alert("Error", "Could not fetch location."); } 
    finally { setLoadingLocation(false); }
  };

  // --- SUBMIT CITIZEN RATING ---
  const submitRating = async (ticketId, rating) => {
    try {
      const response = await fetch(`${SERVER_URL}/rate_ticket`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id: ticketId, rating: rating })
      });
      
      const result = await response.json();
      if (result.status === 'success') {
        Alert.alert("Thank You!", "Your feedback has been recorded.");
        fetchMyReports(); // Refresh the screen to hide the rating buttons
      } else {
        Alert.alert("Error", "Could not submit rating.");
      }
    } catch (error) {
      Alert.alert("Error", "Network connection failed.");
    }
  };

 const handleSubmit = async () => {
    if (!imageUri || !locationText || !description) return Alert.alert("Error", "Please provide all details.");
    
    setIsSubmitting(true); // 🟢 Turn the spinner ON!

    try {
      const response = await fetch(`${SERVER_URL}/submit_report`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ description, location: locationText, imageBase64, userId })
      });
      const result = await response.json();
      if (result.status === 'success') {
        Alert.alert("Success!", "Your report was analyzed by AI and submitted to the correct department.");
       // 🧹 Clear the form so it's empty for the next complaint!
        setImageUri(null);
        setImageBase64(null);
        setDescription('');
        
        // 🚀 THE FIX: Navigate using your actual state variable
        setCurrentScreen('my_reports'); 
        fetchMyReports();
      } else Alert.alert("Error", "Submission failed.");
    } catch (error) {
      Alert.alert("Error", "Network failed.");
    } finally {
      setIsSubmitting(false); // 🔴 Turn the spinner OFF!
    }
  };

  if (currentScreen === 'login') {
    return (
      <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : 'height'} style={styles.authContainer}>
        
        <Text style={styles.header}>Citizen Login</Text>
        
        <TextInput style={styles.inputField} placeholder="Email" value={email} onChangeText={setEmail} autoCapitalize="none" keyboardType="email-address" />
        
        {/* If showOtpField is true, show the code box and verify button. If false, show the 'Send Code' button. */}
        {showOtpField ? (
          <>
            <TextInput style={styles.inputField} placeholder="6-Digit Code" value={otp} onChangeText={setOtp} keyboardType="number-pad" maxLength={6} />
            <TouchableOpacity style={[styles.button, styles.submitButton]} onPress={verifyOtp}>
              <Text style={styles.buttonText}>Verify & Login</Text>
            </TouchableOpacity>
          </>
        ) : (
          <TouchableOpacity style={[styles.button, styles.submitButton]} onPress={requestOtp}>
            <Text style={styles.buttonText}>{isSubmitting ? "Sending..." : "Send Verification Code"}</Text>
          </TouchableOpacity>
        )}
        
      </KeyboardAvoidingView>
    );
  }

  if (currentScreen === 'register') {
    return (
      <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : 'height'} style={styles.authContainer}>
        <Text style={styles.header}>Create Account</Text>
        <TextInput style={styles.inputField} placeholder="Email" value={email} onChangeText={setEmail} autoCapitalize="none" keyboardType="email-address" />
        <TextInput style={styles.inputField} placeholder="Password" value={password} onChangeText={setPassword} secureTextEntry={true} />
        <TouchableOpacity style={[styles.authButton, {backgroundColor: '#28a745'}]} onPress={handleRegister}><Text style={styles.buttonText}>Register</Text></TouchableOpacity>
        <TouchableOpacity onPress={() => setCurrentScreen('login')}><Text style={styles.linkText}>Login here</Text></TouchableOpacity>
      </KeyboardAvoidingView>
    );
  }

  if (currentScreen === 'my_reports') {
    return (
      <View style={styles.container}>
        <View style={[styles.topBar, {paddingTop: 60, paddingHorizontal: 20}]}>
           <TouchableOpacity onPress={() => setCurrentScreen('main')}><Text style={{color: '#007BFF', fontSize: 16, fontWeight: 'bold'}}>← Back</Text></TouchableOpacity>
           <Text style={{fontSize: 18, fontWeight: 'bold'}}>My Reports</Text>
           <View style={{width: 50}} /> 
        </View>
        <ScrollView contentContainerStyle={{padding: 20}}>
          {loadingReports ? <ActivityIndicator size="large" color="#007BFF" style={{marginTop: 50}} /> : myReports.length === 0 ? (
            <Text style={{textAlign: 'center', marginTop: 50}}>You haven't submitted any reports yet.</Text>
          ) : (
            myReports.map((report, index) => (
              <View key={index} style={styles.reportCard}>
                <View style={{flexDirection: 'row', justifyContent: 'space-between', marginBottom: 10}}>
                  <Text style={{fontWeight: 'bold', fontSize: 16}}>{report.category}</Text>
                  <Text style={{color: report.status === 'Resolved' ? '#28a745' : '#dc3545', fontWeight: 'bold'}}>{report.status}</Text>
                </View>
                <Text style={{color: '#333', marginBottom: 5}}>{report.description}</Text>
                <Text style={{color: '#666', fontSize: 12}}>📍 {report.location}</Text>
                {/* --- CITIZEN FEEDBACK UI --- */}
            {report.status === 'Resolved' && !report.rating && (
              <View style={{ marginTop: 15, paddingTop: 10, borderTopWidth: 1, borderColor: '#e0e0e0', alignItems: 'center' }}>
                <Text style={{ fontSize: 13, color: '#555', marginBottom: 8, fontWeight: 'bold' }}>How did we do? Rate this fix:</Text>
                <View style={{ flexDirection: 'row' }}>
                  {[1, 2, 3, 4, 5].map((star) => (
                    <TouchableOpacity 
                      key={star} 
                      onPress={() => submitRating(report.id, star)} 
                      style={{ paddingHorizontal: 5 }}
                    >
                      <Text style={{ fontSize: 26 }}>⭐</Text>
                    </TouchableOpacity>
                  ))}
                </View>
              </View>
            )}
            {/* --------------------------- */}
              </View>
            ))
          )}
        </ScrollView>
      </View>
    );
  }

  return (
    <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : 'height'} style={styles.container}>
      <ScrollView contentContainerStyle={styles.scrollContainer} keyboardShouldPersistTaps="handled">
        <View style={styles.topBar}>
           <TouchableOpacity onPress={fetchMyReports} style={{backgroundColor: '#e9ecef', padding: 8, borderRadius: 5}}><Text style={{fontWeight: 'bold'}}>📋 My Reports</Text></TouchableOpacity>
           <TouchableOpacity onPress={() => {setCurrentScreen('login'); setUserId(null);}}><Text style={styles.logoutText}>Logout</Text></TouchableOpacity>
        </View>
        <Text style={styles.header}>Smart Civic Solutions</Text>
        <Text style={styles.subtext}>Report a civic issue in your area.</Text>
        <TouchableOpacity style={styles.button} onPress={takePhoto}><Text style={styles.buttonText}>{imageUri ? 'Retake Photo' : '1. Take a Photo'}</Text></TouchableOpacity>
        {imageUri && <Image source={{ uri: imageUri }} style={styles.imagePreview} />}
        <TouchableOpacity style={[styles.button, styles.locationButton]} onPress={getLocation}><Text style={styles.buttonText}>{locationText ? 'Update Location' : '2. Get Location'}</Text></TouchableOpacity>
        {loadingLocation ? <ActivityIndicator size="small" color="#28a745" style={{marginBottom: 15}} /> : locationText ? <Text style={styles.resultText}>📍 {locationText}</Text> : null}
        <TextInput style={styles.textArea} placeholder="3. Describe the issue..." value={description} onChangeText={setDescription} multiline={true} numberOfLines={3} />
        {/* --- AI SUBMIT BUTTON --- */}
            {isSubmitting ? (
              <View style={[styles.button, styles.submitButton, { flexDirection: 'row', justifyContent: 'center' }]}>
                <ActivityIndicator size="small" color="#ffffff" style={{ marginRight: 10 }} />
                <Text style={styles.buttonText}>AI is analyzing...</Text>
              </View>
            ) : (
              <TouchableOpacity style={[styles.button, styles.submitButton]} onPress={handleSubmit}>
                <Text style={styles.buttonText}>Submit Report</Text>
              </TouchableOpacity>
            )}
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#f5f5f5' },
  authContainer: { flex: 1, backgroundColor: '#f5f5f5', alignItems: 'center', justifyContent: 'center', padding: 20 },
  scrollContainer: { flexGrow: 1, alignItems: 'center', justifyContent: 'flex-start', padding: 20, paddingTop: 60 },
  topBar: { width: '100%', flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 },
  logoutText: { color: '#dc3545', fontWeight: 'bold', fontSize: 16 },
  header: { fontSize: 24, fontWeight: 'bold', marginBottom: 5, color: '#333' },
  subtext: { fontSize: 16, color: '#666', marginBottom: 30 },
  inputField: { width: '100%', backgroundColor: '#fff', borderWidth: 1, borderColor: '#ddd', borderRadius: 8, padding: 15, fontSize: 16, marginBottom: 15 },
  authButton: { backgroundColor: '#007BFF', padding: 15, borderRadius: 8, width: '100%', alignItems: 'center', marginBottom: 20 },
  linkText: { color: '#666', fontSize: 15 },
  button: { backgroundColor: '#007BFF', padding: 15, borderRadius: 8, width: '100%', alignItems: 'center', marginBottom: 10 },
  locationButton: { backgroundColor: '#28a745', marginTop: 10 },
  submitButton: { backgroundColor: '#dc3545', marginTop: 20, padding: 18 },
  buttonText: { color: '#fff', fontSize: 16, fontWeight: 'bold' },
  resultText: { fontSize: 14, color: '#333', textAlign: 'center', marginBottom: 15, fontWeight: '500' },
  imagePreview: { width: '100%', height: 200, borderRadius: 8, marginBottom: 10 },
  textArea: { width: '100%', backgroundColor: '#fff', borderWidth: 1, borderColor: '#ddd', borderRadius: 8, padding: 15, fontSize: 16, color: '#333', minHeight: 100, textAlignVertical: 'top', marginBottom: 10 },
  reportCard: { backgroundColor: '#fff', padding: 15, borderRadius: 8, marginBottom: 15, shadowColor: '#000', shadowOffset: { width: 0, height: 2 }, shadowOpacity: 0.1, shadowRadius: 4, elevation: 3 }
});