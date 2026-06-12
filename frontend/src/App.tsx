// function App() {
//   return (
//     <div style={{ padding: "20px" }}>
//       <h1>Roster Generator</h1>
//     </div>
//   );
// }

// export default App;

import { useState } from "react";
import axios from "axios";

function App() {
  const [employeesFile, setEmployeesFile] = useState<File | null>(null);
  const [shiftsFile, setShiftsFile] = useState<File | null>(null);

  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");

  const [constraints, setConstraints] = useState("");

  const [result, setResult] = useState<any>(null);

  const handleSubmit = async () => {
    const formData = new FormData();

    formData.append("employees_file", employeesFile!);
    formData.append("shifts_file", shiftsFile!);
    formData.append("start_date", startDate);
    formData.append("end_date", endDate);
    formData.append("constraints", constraints);

    try {
      const res = await axios.post(
        "http://localhost:8000/generate-roster",
        formData
      );

      setResult(res.data);
    } catch (err) {
      console.error(err);
      alert("Error sending request to backend");
    }
  };

  return (
    <div style={{ padding: 20, maxWidth: 600 }}>
      <h1>Roster Generator</h1>

      <hr />

      <div>
        <p>Employees CSV</p>
        <input
          type="file"
          onChange={(e) => setEmployeesFile(e.target.files?.[0] || null)}
        />
      </div>

      <div>
        <p>Shifts CSV</p>
        <input
          type="file"
          onChange={(e) => setShiftsFile(e.target.files?.[0] || null)}
        />
      </div>

      <div>
        <p>Start Date</p>
        <input
          type="date"
          value={startDate}
          onChange={(e) => setStartDate(e.target.value)}
        />
      </div>

      <div>
        <p>End Date</p>
        <input
          type="date"
          value={endDate}
          onChange={(e) => setEndDate(e.target.value)}
        />
      </div>

      <div>
        <p>Constraints (natural language)</p>
        <textarea
          rows={6}
          style={{ width: "100%" }}
          value={constraints}
          onChange={(e) => setConstraints(e.target.value)}
          placeholder="e.g. No employee should work more than 2 night shifts in a row"
        />
      </div>

      <button onClick={handleSubmit} style={{ marginTop: 10 }}>
        Generate Roster
      </button>

      <hr />

      {result && (
        <div>
          <h3>Backend Response</h3>
          <pre>{JSON.stringify(result, null, 2)}</pre>
        </div>
      )}
    </div>
  );
}

export default App;