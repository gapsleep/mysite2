// JavaScript код с формы будет отправлять POST запрос:
const response = await fetch('/api/create_booking', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
        fullName: 'Иванов Иван Иванович',
        phone: '+7 (999) 123-45-67',
        email: 'ivanov@example.com',
        checkinDate: '2024-06-15',
        checkoutDate: '2024-06-20',
        guests: 2,
        roomType: 'Эконом'
    })
});